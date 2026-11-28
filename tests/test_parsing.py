import shutil
from pathlib import Path

import pymupdf
import pytest

from app import parsing

FIXTURES = Path(__file__).parent / "fixtures"


def test_pdf_text_is_on_expected_page():
    path = FIXTURES / "three_pages.pdf"

    pages = parsing.parse_pdf(path)

    assert len(pages) == 3
    assert "refund within 30 days" in pages[1]
    assert "refund" not in pages[0]
    assert "refund" not in pages[2]


def test_pdf_without_text_is_rejected(tmp_path):
    path = tmp_path / "empty.pdf"
    document = pymupdf.open()
    document.new_page()
    document.save(path)

    with pytest.raises(ValueError):
        parsing.parse_pdf(path)


@pytest.mark.skipif(not parsing.SOFFICE_PATH, reason="LibreOffice is not installed")
def test_docx_is_converted_with_real_pages(tmp_path):
    path = tmp_path / "two_pages.docx"
    shutil.copy(FIXTURES / "two_pages.docx", path)

    pages, has_page_numbers = parsing.parse_document(path)

    assert has_page_numbers
    assert len(pages) == 2
    assert "delivery takes 14 days" in pages[1]
