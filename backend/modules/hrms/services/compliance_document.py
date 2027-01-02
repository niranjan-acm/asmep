import base64
import binascii
from io import BytesIO

from docx import Document

from kernel.common.exceptions import DomainError
from modules.hrms.services.employee_records import cipher
from modules.hrms.services.offer_document import pdf


def protect(value: str) -> str:
    return cipher().encrypt(value.encode()).decode() if value else ""


def reveal(value: str) -> str:
    return cipher().decrypt(value.encode()).decode() if value else ""


def upload(value: str) -> bytes:
    try:
        raw = base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error) as exc:
        raise DomainError("Invalid attachment.") from exc
    if len(raw) > 5242880 or not raw.startswith(b"%PDF-") or b"%%EOF" not in raw[-1024:]:
        raise DomainError("Choose a PDF up to 5 MB.")
    return cipher().encrypt(raw)


def download(content: bytes) -> dict:
    return file_result(cipher().decrypt(bytes(content)), "document.pdf")


def file_result(raw: bytes, name: str) -> dict:
    return {"filename": name, "data": base64.b64encode(raw).decode()}


def render(title: str, lines: list[str]) -> bytes:
    document = Document()
    document.add_heading(title, 1)
    for line in lines:
        document.add_paragraph("".join(c for c in line if c.isprintable() or c in "\n\t"))
    stream = BytesIO()
    document.save(stream)
    return pdf(stream.getvalue())
