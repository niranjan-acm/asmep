"""Bounded, in-memory XLSX intake. The caller must close the returned workbook."""

from io import BytesIO
from pathlib import PurePath
from xml.parsers import expat
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, is_zipfile

from openpyxl import load_workbook
from openpyxl.workbook.workbook import Workbook

MAX_UPLOAD = 5 * 1024 * 1024
MAX_EXPANDED = 32 * 1024 * 1024
MAX_PARTS = 256
MAX_ELEMENTS = 300_000
XLSX_MAIN = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"


class ImportFileError(ValueError):
    """Stable public error without workbook values or internal exception details."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        super().__init__(message)


def _unsafe(*_args: object) -> None:
    raise ImportFileError("FILE_004", "Unsupported or unsafe workbook content.")


def _invalid() -> None:
    raise ImportFileError("FILE_003", "Cannot read this Excel workbook.")


def _inspect_xml(name: str, data: bytes, remaining: int) -> int:
    parser = expat.ParserCreate(namespace_separator="}")
    depth = 0
    main_type = False

    def start(tag: str, attrs: dict[str, str]) -> None:
        nonlocal depth, remaining, main_type
        depth += 1
        remaining -= 1
        local = tag.rsplit("}", 1)[-1].lower()
        if depth > 64 or remaining < 0 or len(attrs) > 128:
            _unsafe()
        # Cell formulas use f. Excel dropdown references use formula1.
        if local in {"f", "externalreference", "externalreferences", "oleobject"}:
            _unsafe()
        if local == "relationship":
            mode = attrs.get("TargetMode", "Internal").strip().lower()
            target = attrs.get("Target", "").strip()
            kind = attrs.get("Type", "").lower()
            if mode != "internal" or ":" in target or target.startswith(("//", "\\")):
                _unsafe()
            if any(key in kind for key in ("externallink", "vbaproject", "macrosheet")):
                _unsafe()
        content_type = attrs.get("ContentType", "").lower()
        if any(key in content_type for key in ("macro", "vba", "externallink")):
            _unsafe()
        if attrs.get("PartName") == "/xl/workbook.xml" and content_type == XLSX_MAIN:
            main_type = True

    def end(_tag: str) -> None:
        nonlocal depth
        depth -= 1

    parser.StartDoctypeDeclHandler = _unsafe
    parser.EntityDeclHandler = _unsafe
    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.Parse(data, True)
    if name == "[Content_Types].xml" and not main_type:
        _invalid()
    return remaining


def _inspect_package(stream: BytesIO) -> None:
    with ZipFile(stream) as archive:
        parts = archive.infolist()
        if len(parts) > MAX_PARTS or sum(p.file_size for p in parts) > MAX_EXPANDED:
            _unsafe()
        required = {"[Content_Types].xml", "_rels/.rels", "xl/workbook.xml", "xl/_rels/workbook.xml.rels"}
        seen: set[str] = set()
        remaining = MAX_ELEMENTS
        for part in parts:
            name = part.filename
            key = name.casefold()
            if (
                key in seen
                or name.startswith("/")
                or "\\" in name
                or ".." in name.split("/")
                or part.flag_bits & 1
                or part.compress_type not in (ZIP_STORED, ZIP_DEFLATED)
            ):
                _unsafe()
            seen.add(key)
            if part.is_dir():
                continue
            if not key.endswith((".xml", ".rels")) or key.startswith(
                ("xl/externallinks/", "xl/macrosheets/", "xl/embeddings/", "xl/activex/")
            ):
                _unsafe()
            required.discard(name)
            remaining = _inspect_xml(name, archive.read(part), remaining)
        if required:
            _invalid()


def parse_employee_import(*, filename: str, content: bytes) -> Workbook:
    """Check the container before opening sheets. Template and row checks follow separately."""
    if PurePath(filename).suffix.lower() != ".xlsx":
        raise ImportFileError("FILE_001", "Upload an .xlsx file.")
    if len(content) > MAX_UPLOAD:
        raise ImportFileError("FILE_002", "The workbook exceeds the 5 MiB upload limit.")
    stream = BytesIO(content)
    try:
        if not is_zipfile(stream):
            _invalid()
        _inspect_package(stream)
        stream.seek(0)
        book = load_workbook(stream, read_only=True, data_only=False, keep_links=False)
        if not book.worksheets:
            book.close()
            _invalid()
        return book
    except ImportFileError:
        raise
    except Exception:
        # ZIP, XML and openpyxl readers expose different errors for malformed packages.
        raise ImportFileError("FILE_003", "Cannot read this Excel workbook.") from None
