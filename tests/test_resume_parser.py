"""Unit tests for resume file validation and PDF/DOCX parsing."""

import io
import pymupdf
import pytest
from docx import Document

from backend.services.resume_parser import ResumeParseError, parse_resume, validate_resume_file


def _make_pdf_bytes(text: str) -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    buf = doc.tobytes()
    doc.close()
    return buf


def _make_docx_bytes(lines: list[str]) -> bytes:
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def test_parse_valid_pdf():
    pdf_bytes = _make_pdf_bytes(
        "Alex Rivera - Python Developer. Built FastAPI REST APIs with PostgreSQL and pytest."
    )
    name, file_type, text = parse_resume("My Resume!.pdf", pdf_bytes, 5 * 1024 * 1024)
    assert file_type == "pdf"
    assert name.endswith(".pdf")
    assert "FastAPI" in text


def test_parse_valid_docx():
    docx_bytes = _make_docx_bytes(
        [
            "Alex Rivera",
            "Skills: Python, FastAPI, SQL, Git, Pytest",
            "Project: Built a task manager web API with PostgreSQL.",
        ]
    )
    name, file_type, text = parse_resume("resume.docx", docx_bytes, 5 * 1024 * 1024)
    assert file_type == "docx"
    assert name == "resume.docx"
    assert "PostgreSQL" in text


def test_reject_unsupported_extension():
    with pytest.raises(ResumeParseError, match="Unsupported file format"):
        validate_resume_file("resume.txt", b"hello world", 1024 * 1024)


def test_reject_oversized_file():
    with pytest.raises(ResumeParseError, match="maximum allowed size"):
        validate_resume_file("resume.pdf", b"%PDF-" + b"a" * 2048, 1024)


def test_reject_fake_pdf_magic_bytes():
    with pytest.raises(ResumeParseError, match="valid PDF"):
        validate_resume_file("fake.pdf", b"not actually a pdf file", 1024 * 1024)


def test_reject_empty_file():
    with pytest.raises(ResumeParseError, match="empty"):
        validate_resume_file("empty.pdf", b"", 1024 * 1024)
