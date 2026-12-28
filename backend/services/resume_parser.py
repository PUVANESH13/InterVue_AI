"""Resume file validation and text extraction for PDF and DOCX files."""

import io
import re
from pathlib import Path

import pymupdf
from docx import Document

ALLOWED_EXTENSIONS = {".pdf": "pdf", ".docx": "docx"}
CONTENT_TYPES = {
    "pdf": "application/pdf",
    "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
}
_SAFE_NAME_RE = re.compile(r"[^A-Za-z0-9._-]+")


class ResumeParseError(Exception):
    """Raised when an uploaded resume is invalid or cannot be parsed."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def sanitize_filename(filename: str) -> str:
    base = Path(filename or "resume").name
    cleaned = _SAFE_NAME_RE.sub("_", base).strip("._")
    return cleaned or "resume"


def validate_resume_file(filename: str, file_bytes: bytes, max_size_bytes: int) -> tuple[str, str]:
    """Validate file extension and size. Returns (sanitized_filename, file_type)."""
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ResumeParseError(
            "Unsupported file format. Please upload a PDF (.pdf) or Word (.docx) resume."
        )
    if not file_bytes:
        raise ResumeParseError("The uploaded resume file is empty.")
    if len(file_bytes) > max_size_bytes:
        max_mb = max_size_bytes // (1024 * 1024)
        raise ResumeParseError(
            f"Resume file exceeds the maximum allowed size of {max_mb} MB."
        )
    file_type = ALLOWED_EXTENSIONS[ext]
    # Basic magic-byte check to catch renamed invalid files
    if file_type == "pdf" and not file_bytes.lstrip().startswith(b"%PDF"):
        raise ResumeParseError("The uploaded file does not appear to be a valid PDF document.")
    if file_type == "docx" and not file_bytes.startswith(b"PK"):
        raise ResumeParseError("The uploaded file does not appear to be a valid DOCX document.")
    return safe_name, file_type


def extract_text_from_pdf(file_bytes: bytes) -> str:
    """Extract readable text from a PDF using PyMuPDF."""
    try:
        with pymupdf.open(stream=file_bytes, filetype="pdf") as doc:
            pages = [page.get_text("text") for page in doc]
    except Exception as exc:
        raise ResumeParseError(
            "Could not parse the PDF file. Please ensure it is not corrupted or password-protected."
        ) from exc
    return _normalize_whitespace("\n\n".join(pages))


def extract_text_from_docx(file_bytes: bytes) -> str:
    """Extract readable text from paragraphs and tables of a DOCX file."""
    try:
        doc = Document(io.BytesIO(file_bytes))
    except Exception as exc:
        raise ResumeParseError(
            "Could not parse the DOCX file. Please ensure it is a valid Word document."
        ) from exc

    parts: list[str] = []
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text:
            parts.append(text)
    for table in doc.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                parts.append(row_text)
    return _normalize_whitespace("\n".join(parts))


def parse_resume(filename: str, file_bytes: bytes, max_size_bytes: int) -> tuple[str, str, str]:
    """Validate and extract text from a PDF or DOCX resume.

    Returns (sanitized_filename, file_type, extracted_text).
    """
    safe_name, file_type = validate_resume_file(filename, file_bytes, max_size_bytes)
    text = extract_text_from_pdf(file_bytes) if file_type == "pdf" else extract_text_from_docx(file_bytes)
    if len(text) < 30:
        raise ResumeParseError(
            "Could not extract enough readable text from the resume. "
            "If this is a scanned image PDF, please upload a text-based PDF or DOCX file."
        )
    return safe_name, file_type, text


def _normalize_whitespace(text: str) -> str:
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.splitlines()]
    cleaned = "\n".join(line for line in lines if line)
    return cleaned.strip()
