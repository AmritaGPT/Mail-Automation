import os
import pypdf

def extract_text_from_pdf(pdf_path: str) -> str:
    """
    Extracts text content from a PDF file using pypdf.
    Returns the extracted text, or raises an exception on error.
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
                extracted_content.append(text.strip())
        
        full_text = "\n\n--- Page {} ---\n\n".join(extracted_content)
        # Apply page formatting if we have multiple pages
        formatted_text = ""
        for i, text in enumerate(extracted_content):
            formatted_text += f"\n--- Page {i+1} ---\n{text}\n"
            
        final_text = formatted_text.strip()
        
        if not final_text:
            return "[Warning: PDF was read but no text could be extracted. It might be scanned or image-only.]"
            
        return final_text
    except Exception as e:
        raise RuntimeError(f"Failed to process PDF {pdf_path}: {str(e)}")
