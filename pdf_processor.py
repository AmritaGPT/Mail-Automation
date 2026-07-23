import os
import re
import pypdf

def clean_extracted_text(text: str) -> str:
    """Strips control characters, null bytes, and fixes excessive vertical whitespace."""
    if not text:
        return ""
    # Strip non-printable control characters except newline and tab
    cleaned = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    # Normalize multiple blank lines (3 or more -> 2)
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)
    return cleaned.strip()

def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extracts text content from a PDF file using pypdf.
    Returns the extracted text with page demarcation, or raises an exception on error.
    """
    if not os.path.exists(pdf_path):
        raise FileNotFoundError(f"PDF file not found: {pdf_path}")
        
    try:
        reader = pypdf.PdfReader(pdf_path)
        num_pages = len(reader.pages)
        
        extracted_content = []
        for i in range(num_pages):
            page = reader.pages[i]
            text = page.extract_text()
            if text:
                cleaned = clean_extracted_text(text)
                if cleaned:
                    extracted_content.append(cleaned)
        
        if not extracted_content:
            return "[Warning: PDF was read but no text could be extracted. It might be scanned or image-only.]"
            
        formatted_text = ""
        for i, text in enumerate(extracted_content):
            formatted_text += f"\n--- Page {i+1} ---\n{text}\n"
            
        return formatted_text.strip()
    except Exception as e:
        raise RuntimeError(f"Failed to process PDF {pdf_path}: {str(e)}")

def extract_pdf_metadata(pdf_path: str) -> dict:
    """Extracts basic metadata attributes from a PDF file."""
    if not os.path.exists(pdf_path):
        return {}
    try:
        reader = pypdf.PdfReader(pdf_path)
        meta = reader.metadata or {}
        return {
            "num_pages": len(reader.pages),
            "title": str(meta.get("/Title", "") or ""),
            "author": str(meta.get("/Author", "") or ""),
            "creator": str(meta.get("/Creator", "") or ""),
            "producer": str(meta.get("/Producer", "") or ""),
        }
    except Exception:
        return {}

