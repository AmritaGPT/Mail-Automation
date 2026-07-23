import pytest
from pdf_processor import clean_extracted_text, extract_pdf_metadata

def test_clean_extracted_text():
    raw = "Hello\x00 World!\x07\n\n\n\nSection 1"
    cleaned = clean_extracted_text(raw)
    assert "\x00" not in cleaned
    assert "\x07" not in cleaned
    assert "Hello World!" in cleaned
    assert "Section 1" in cleaned

def test_extract_pdf_metadata_non_existent():
    meta = extract_pdf_metadata("non_existent_file.pdf")
    assert meta == {}
