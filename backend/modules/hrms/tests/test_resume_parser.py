import shutil

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile

from kernel.common.exceptions import DomainError
from modules.hrms.services import resume_parser as parser


def test_suggestions():
    choices = {
        "qualification": [{"id": "1", "name": "BE"}],
        "skills": [{"id": "2", "name": "CAD"}, {"id": "3", "name": "cad"}],
        "languages": [{"id": "4", "name": "Hindi"}],
    }
    text = "Test Person\nname@example.org\nSkills: CAD\nLanguages: Hindi\nDegree: BE\nExpected CTC: 5 LPA"
    result = parser.suggestions(text, choices)
    assert result["fields"]["qualification"] == "1"
    assert result["fields"]["languages"] == ["4"]
    assert "skills" not in result["fields"] and "expected_ctc" not in result["fields"]
    assert result["warnings"] and not result["missing"]


@pytest.mark.parametrize("name", ["resume.doc", "bad.pdf", "bad.docx", "resume.pdf.exe"])
def test_malformed(name):
    with pytest.raises(DomainError) as error:
        parser.extract(SimpleUploadedFile(name, b"PRIVATE_MARKER"))
    assert "PRIVATE_MARKER" not in str(error.value)


def test_limit():
    with pytest.raises(DomainError):
        parser.extract(SimpleUploadedFile("huge.pdf", b"x" * (parser.LIMIT + 1)))


def pdf_bytes(content):
    # Minimal one-page fixture with a real xref table for Poppler.
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 400 400] "
        b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Length %d >>\nstream\n%s\nendstream" % (len(content), content),
    ]
    raw = b"%PDF-1.4\n"
    offsets = []
    for index, obj in enumerate(objects, 1):
        offsets.append(len(raw))
        raw += b"%d 0 obj\n%s\nendobj\n" % (index, obj)
    start = len(raw)
    raw += b"xref\n0 6\n0000000000 65535 f \n"
    for offset in offsets:
        raw += b"%010d 00000 n \n" % offset
    return raw + b"trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" % start


@pytest.mark.skipif(not shutil.which("pdftotext"), reason="Requires Poppler")
@pytest.mark.parametrize("content", [b"BT /F1 12 Tf 20 200 Td (Name: Test Person) Tj ET", b" "])
def test_pdf_output_and_scan(content):
    _, _, text = parser.extract(SimpleUploadedFile("test.pdf", pdf_bytes(content)))
    result = parser.suggestions(text, {})
    if content.strip():
        assert result["fields"]["last_name"] == "Person"
    else:
        assert not result["fields"] and result["warnings"]
