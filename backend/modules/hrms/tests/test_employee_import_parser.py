"""Synthetic XLSX inputs only. No database or filesystem fixtures."""

from contextlib import closing
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import pytest
from openpyxl import Workbook

from modules.hrms.services import employee_import_parser as parser
from modules.hrms.services.employee_import_template import build_employee_import_template


def _workbook(value: str = "0007") -> bytes:
    book = Workbook()
    book.active.title = "Employee Master"
    book.active["A2"] = value
    output = BytesIO()
    book.save(output)
    return output.getvalue()


def _extra_part(name: str, content: bytes) -> bytes:
    output = BytesIO(_workbook())
    with ZipFile(output, "a", compression=ZIP_DEFLATED) as archive:
        archive.writestr(name, content)
    return output.getvalue()


def _reject(data: bytes, code: str, filename: str = "sample.xlsx") -> None:
    with pytest.raises(parser.ImportFileError) as caught:
        parser.parse_employee_import(filename=filename, content=data)
    assert caught.value.code == code
    assert "PRIVATE_MARKER" not in str(caught.value)


def test_generated_template_with_dropdown_references() -> None:
    data = build_employee_import_template({"Company": ["Example"], "Branch": ["Office [001]"]})
    with closing(parser.parse_employee_import(filename="template.XLSX", content=data)) as book:
        assert book.sheetnames == ["Instructions", "Employee Master", "Master Data"]
        assert book["Master Data"]["A2"].value == "Example"


def test_preserves_text_codes() -> None:
    with closing(parser.parse_employee_import(filename="sample.xlsx", content=_workbook())) as book:
        assert book["Employee Master"]["A2"].value == "0007"


@pytest.mark.parametrize("suffix", ["xls", "xlsm", "csv", "xlsx.exe", ""])
def test_extension(suffix: str) -> None:
    _reject(_workbook(), "FILE_001", f"sample.{suffix}")


def test_upload_limit() -> None:
    _reject(b"x" * (parser.MAX_UPLOAD + 1), "FILE_002")


@pytest.mark.parametrize("data", [b"", b"PRIVATE_MARKER", b"PK"])
def test_malformed_input(data: bytes) -> None:
    _reject(data, "FILE_003")


def test_incomplete_package() -> None:
    stream = BytesIO()
    with ZipFile(stream, "w") as archive:
        archive.writestr("sample.xml", "<sample/>")
    _reject(stream.getvalue(), "FILE_003")


def test_cell_formula() -> None:
    _reject(_workbook("=PRIVATE_MARKER"), "FILE_004")


@pytest.mark.parametrize(
    ("name", "data"),
    [
        ("xl/vbaProject.bin", b"PRIVATE_MARKER"),
        ("xl/externalLinks/externalLink1.xml", b"<externalLink/>"),
        ("xl/extra.rels", b'<Relationships><Relationship TargetMode="External"/></Relationships>'),
        ("extra.xml", b"<!DOCTYPE sample><sample/>"),
        ("extra.xml", b"<a>" * 65 + b"</a>" * 65),
    ],
)
def test_unsafe_parts(name: str, data: bytes) -> None:
    _reject(_extra_part(name, data), "FILE_004")


@pytest.mark.parametrize("limit", ["MAX_EXPANDED", "MAX_PARTS", "MAX_ELEMENTS"])
def test_package_limits(monkeypatch: pytest.MonkeyPatch, limit: str) -> None:
    monkeypatch.setattr(parser, limit, 1)
    _reject(_workbook(), "FILE_004")
