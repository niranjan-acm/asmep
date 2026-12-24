"""Local extraction only. No upload is persisted during preview."""

import os
import re
import selectors
import subprocess
import time
import zlib
from datetime import datetime
from io import BytesIO
from pathlib import Path
from xml.etree import ElementTree as XML
from zipfile import BadZipFile, ZipFile

from kernel.common.exceptions import DomainError

LIMIT = 5 * 1024 * 1024
MAX_TEXT = 50000


def _docx(raw):
    with ZipFile(BytesIO(raw)) as archive:
        parts = archive.infolist()
        if len(parts) > 300 or sum(p.file_size for p in parts) > 20 * 1024 * 1024:
            raise ValueError
        names = {p.filename for p in parts}
        if len(names) != len(parts) or not {"[Content_Types].xml", "word/document.xml"} <= names:
            raise ValueError
        for part in parts:
            name = part.filename.lower()
            if part.flag_bits & 1 or part.compress_type not in (0, 8) or name.endswith((".bin", ".exe")):
                raise ValueError
            if not name.endswith((".xml", ".rels")):
                continue
            data = archive.read(part)
            if b"\x00" in data or b"<!DOCTYPE" in data or b"<!ENTITY" in data or b"macroEnabled" in data:
                raise ValueError
        if b"wordprocessingml.document.main+xml" not in archive.read("[Content_Types].xml"):
            raise ValueError
        xml = archive.read("word/document.xml")
        if len(xml) > 3 * 1024 * 1024:
            raise ValueError
        root = XML.fromstring(xml)
        ns = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"
        if root.tag != ns + "document":
            raise ValueError
        return "\n".join("".join(t.text or "" for t in p.iter(ns + "t")) for p in root.iter(ns + "p"))


def _read_pdf(process, raw):
    deadline = time.monotonic() + 5
    output = bytearray()
    pending = memoryview(raw)
    with selectors.DefaultSelector() as streams:
        streams.register(process.stdin, selectors.EVENT_WRITE)
        streams.register(process.stdout, selectors.EVENT_READ)
        while streams.get_map():
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError
            for key, _ in streams.select(remaining):
                if key.fileobj is process.stdin:
                    pending = pending[os.write(key.fd, pending[:4096]) :]
                    if not pending:
                        streams.unregister(key.fd)
                        process.stdin.close()
                else:
                    chunk = os.read(key.fd, 8192)
                    if not chunk:
                        streams.unregister(key.fd)
                    output.extend(chunk)
                    if len(output) > MAX_TEXT * 4:
                        raise ValueError
    if process.wait(timeout=max(0, deadline - time.monotonic())):
        raise ValueError
    return output.decode("utf-8", "replace")


def _pdf(raw):
    if not raw.startswith(b"%PDF-") or b"%%EOF" not in raw[-1024:]:
        raise ValueError
    try:
        with subprocess.Popen(
            ["pdftotext", "-q", "-f", "1", "-l", "6", "-enc", "UTF-8", "-", "-"],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        ) as process:
            try:
                return _read_pdf(process, raw)
            finally:
                if process.poll() is None:
                    process.kill()
    except (OSError, subprocess.TimeoutExpired) as exc:
        raise DomainError("PDF extraction unavailable. Try DOCX or manual entry.") from exc


def extract(upload):
    extension = Path(upload.name).suffix.lower()
    if extension not in (".pdf", ".docx") or not 0 < upload.size <= LIMIT:
        raise DomainError("Choose a PDF or DOCX up to 5 MiB.")
    upload.seek(0)
    raw = upload.read(LIMIT + 1)
    upload.seek(0)
    if len(raw) > LIMIT:
        raise DomainError("Resume exceeds 5 MiB.")
    try:
        text = _pdf(raw) if extension == ".pdf" else _docx(raw)
    except DomainError:
        raise
    except (ValueError, BadZipFile, XML.ParseError, RuntimeError, LookupError, OSError, EOFError, zlib.error) as exc:
        raise DomainError("Unreadable or unsupported resume. Use manual entry.") from exc
    return extension[1:], raw, text[:MAX_TEXT].replace("\x00", "").strip()


LABELS = {
    "full_name": ("name", "full name"),
    "phone": ("phone", "mobile", "contact number"),
    "alternate_phone": ("alternate phone", "alternate mobile"),
    "birth_date": ("dob", "date of birth"),
    "gender": ("gender",),
    "city": ("city", "current location"),
    "state": ("state",),
    "address": ("address", "current address"),
    "pin_code": ("pin", "pin code", "pincode"),
    "experience_years": ("experience", "total experience"),
    "current_company": ("current company", "current employer"),
    "designation": ("designation", "current designation"),
    "current_ctc": ("current ctc",),
    "expected_ctc": ("expected ctc",),
    "notice_days": ("notice period",),
    "available_on": ("available from", "expected joining date"),
    "qualification": ("qualification", "highest qualification", "degree"),
    "institute": ("institute", "university", "college"),
    "passing_year": ("passing year", "year of passing"),
    "skills": ("skills", "technical skills", "key skills"),
    "languages": ("languages", "languages known"),
}


def suggestions(text, choices):
    lines = [line.strip()[:500] for line in text.splitlines() if line.strip()]
    fields = {}
    warnings = []
    for key, labels in LABELS.items():
        pattern = re.compile(r"^(?:" + "|".join(labels) + r")\s*[:\-]\s*(.+)$", re.I)
        for line in lines:
            if found := pattern.match(line):
                fields[key] = found[1].strip()
                break
    if match := re.search(r"[\w.+-]{1,64}@[\w.-]{1,150}\.[a-zA-Z]{2,20}\b", text):
        fields["email"] = match[0]
    if "phone" not in fields and (match := re.search(r"(?<!\d)\+?\d[\d ()-]{8,17}\d(?!\d)", text)):
        fields["phone"] = match[0]
    name = fields.pop("full_name", "")
    if not name:
        for line in lines[:3]:
            if re.fullmatch(r"[^\W\d_]+(?: [^\W\d_]+){1,3}", line) and line.lower() != "curriculum vitae":
                name = line
                warnings.append("Check the name suggested from the resume heading.")
                break
    if name:
        parts = name.split()
        fields["first_name"] = parts[0]
        if len(parts) > 1:
            fields.update(last_name=parts[-1], middle_name=" ".join(parts[1:-1]))
    for key in ("birth_date", "available_on"):
        if key not in fields:
            continue
        value = fields.pop(key)
        for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
            try:
                fields[key] = datetime.strptime(value, fmt).date().isoformat()
                break
            except ValueError:
                continue
        if key not in fields:
            warnings.append("Check " + key.replace("_", " ") + " manually.")
    for key, suffix in (("experience_years", "years?"), ("notice_days", "days?"), ("passing_year", "")):
        if key in fields:
            value = fields.pop(key)
            if match := re.fullmatch(r"(\d+(?:\.\d+)?)\s*(?:" + suffix + ")?", value, re.I):
                fields[key] = match[1]
            else:
                warnings.append("Check " + key.replace("_", " ") + " manually.")
    for key in ("current_ctc", "expected_ctc"):
        if key in fields and not re.fullmatch(r"\d+(?:\.\d{1,2})?", fields[key]):
            fields.pop(key)
            warnings.append("Enter annual compensation manually. Check units.")
    for key in ("skills", "languages", "qualification"):
        raw = fields.pop(key, "")
        matches = []
        for label in re.split(r"[,;|]", raw)[:50]:
            if not label.strip():
                continue
            ids = [row["id"] for row in choices[key] if row["name"].casefold() == label.strip().casefold()]
            if len(ids) == 1:
                matches.append(ids[0])
            else:
                warnings.append("Review unmatched or ambiguous " + key + " in the resume.")
        if matches:
            fields[key] = list(dict.fromkeys(matches)) if key != "qualification" else matches[0]
    if not text:
        warnings.append("No readable text. Use manual entry. Scanned images are not processed.")
    return {
        "fields": fields,
        "missing": [k for k in ("first_name", "email") if not fields.get(k)],
        "warnings": list(dict.fromkeys(warnings)),
        "preview": text,
    }
