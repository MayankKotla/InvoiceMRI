"""Extract raw text from an uploaded medical bill (PDF or image).

Text-layer PDFs are parsed directly with pdfplumber (fast, accurate).
Image files and scanned/flattened PDFs fall back to Tesseract OCR.
"""
from __future__ import annotations

import io

import pdfplumber
import pytesseract
from PIL import Image

MIN_CHARS_PER_PAGE_FOR_TEXT_LAYER = 20


def extract_text_from_pdf(file_bytes: bytes) -> tuple[str, int]:
    """Returns (full_text, page_count). Falls back to OCR per-page if a page
    has no usable text layer (i.e. it's a scanned image inside the PDF)."""
    text_chunks: list[str] = []
    page_count = 0

    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        page_count = len(pdf.pages)
        for page in pdf.pages:
            page_text = page.extract_text() or ""
            if len(page_text.strip()) >= MIN_CHARS_PER_PAGE_FOR_TEXT_LAYER:
                text_chunks.append(page_text)
            else:
                # Fall back to OCR on a rendered image of this page.
                pil_image = page.to_image(resolution=300).original
                ocr_text = pytesseract.image_to_string(pil_image)
                text_chunks.append(ocr_text)

    return "\n\n".join(text_chunks), page_count


def extract_text_from_image(file_bytes: bytes) -> tuple[str, int]:
    image = Image.open(io.BytesIO(file_bytes))
    text = pytesseract.image_to_string(image)
    return text, 1


def extract_text(file_bytes: bytes, content_type: str, filename: str) -> tuple[str, int]:
    is_pdf = content_type == "application/pdf" or filename.lower().endswith(".pdf")
    if is_pdf:
        return extract_text_from_pdf(file_bytes)
    return extract_text_from_image(file_bytes)
