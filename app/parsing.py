import re
import subprocess
import tempfile
from pathlib import Path

import docx
import pymupdf

from app.config import SOFFICE_PATH


def clean_block(text: str) -> str:
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)
    return " ".join(text.split())


def parse_pdf(path: Path) -> list[str]:
    pages = []
    with pymupdf.open(stream=path.read_bytes()) as doc:
        for page in doc:
            blocks = page.get_text("blocks", flags=pymupdf.TEXT_MEDIABOX_CLIP)
            paragraphs = [clean_block(block[4]) for block in blocks]
            pages.append("\n".join(p for p in paragraphs if p))
    if not any(pages):
        raise ValueError("No extractable text found. Scanned PDFs are not supported.")

    return pages


def convert_docx_to_pdf(path: Path) -> Path:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile:
        subprocess.run(
            [
                SOFFICE_PATH,
                f"-env:UserInstallation={Path(profile).as_uri()}",
                "--headless",
                "--convert-to",
                "pdf",
                "--outdir",
                str(path.parent),
                str(path),
            ],
            capture_output=True,
            timeout=120,
            check=False,
        )

    pdf_path = path.with_suffix(".pdf")

    if not pdf_path.exists():
        raise ValueError("Could not convert DOCX file to PDF.")

    return pdf_path


def parse_docx_fallback(path: Path) -> list[str]:
    document = docx.Document(path)
    paragraphs = [p.text.strip() for p in document.paragraphs]
    text = "\n".join(p for p in paragraphs if p)
    if not text:
        raise ValueError("No text found in the document.")

    return [text]


def parse_document(path: Path) -> tuple[list[str], bool]:
    if path.suffix == ".pdf":
        return parse_pdf(path), True
    if SOFFICE_PATH:
        return parse_pdf(convert_docx_to_pdf(path)), True
    return parse_docx_fallback(path), False
