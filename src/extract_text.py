"""
extract_text.py
--------------
Extracts all textual content from PDF files (Inspection Report & Thermal Report).
Uses pdfplumber for rich text + table extraction, with PyMuPDF as fallback.
Supports any similar inspection-style PDF documents.
"""

import logging
from pathlib import Path
from typing import Optional

import pdfplumber
import fitz  # PyMuPDF

logger = logging.getLogger(__name__)


def extract_text_pdfplumber(pdf_path: str) -> dict:
    """
    Extract text page-by-page using pdfplumber.
    Also captures any tables found on each page.

    Args:
        pdf_path: Absolute or relative path to the PDF file.

    Returns:
        dict with keys:
            - 'full_text': concatenated text of all pages
            - 'pages': list of {page_num, text, tables}
            - 'source': file name
    """
    result = {
        "source": Path(pdf_path).name,
        "full_text": "",
        "pages": []
    }

    try:
        with pdfplumber.open(pdf_path) as pdf:
            all_text_parts = []

            for page_num, page in enumerate(pdf.pages, start=1):
                # Extract plain text from the page
                page_text = page.extract_text() or ""

                # Extract tables (list of rows, each row is a list of cell strings)
                raw_tables = page.extract_tables() or []
                tables_as_text = []
                for table in raw_tables:
                    # Convert each table to a simple pipe-delimited string for the LLM
                    rows = []
                    for row in table:
                        cells = [str(c).strip() if c else "" for c in row]
                        rows.append(" | ".join(cells))
                    tables_as_text.append("\n".join(rows))

                # Combine text + table text for this page
                combined = page_text
                if tables_as_text:
                    combined += "\n\n[TABLES ON PAGE {}]\n".format(page_num)
                    combined += "\n\n".join(tables_as_text)

                all_text_parts.append(combined)
                result["pages"].append({
                    "page_num": page_num,
                    "text": page_text,
                    "tables": tables_as_text
                })

            result["full_text"] = "\n\n--- PAGE BREAK ---\n\n".join(all_text_parts)

    except Exception as e:
        logger.warning(f"pdfplumber failed for {pdf_path}: {e}. Trying PyMuPDF fallback.")
        result = _extract_text_pymupdf_fallback(pdf_path)

    return result


def _extract_text_pymupdf_fallback(pdf_path: str) -> dict:
    """
    Fallback text extraction using PyMuPDF (fitz).
    Used when pdfplumber cannot parse the file correctly.
    """
    result = {
        "source": Path(pdf_path).name,
        "full_text": "",
        "pages": []
    }

    doc = fitz.open(pdf_path)
    all_text_parts = []

    for page_num in range(len(doc)):
        page = doc[page_num]
        # Extract text with layout preservation
        page_text = page.get_text("text")
        all_text_parts.append(page_text)
        result["pages"].append({
            "page_num": page_num + 1,
            "text": page_text,
            "tables": []
        })

    result["full_text"] = "\n\n--- PAGE BREAK ---\n\n".join(all_text_parts)
    doc.close()
    return result


def extract_text_from_pdf(pdf_path: str) -> dict:
    """
    Public entry point: extracts text from a PDF file.
    Tries pdfplumber first, falls back to PyMuPDF.

    Args:
        pdf_path: Path to the PDF file.

    Returns:
        Extraction result dict (see extract_text_pdfplumber for structure).
    """
    path = Path(pdf_path)
    if not path.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")
    if path.suffix.lower() != ".pdf":
        raise ValueError(f"Expected a .pdf file, got: {pdf_path}")

    logger.info(f"Extracting text from: {path.name}")
    result = extract_text_pdfplumber(pdf_path)
    char_count = len(result["full_text"].strip())

    # If almost no text was found, the PDF might be scanned/image-based
    if char_count < 100:
        logger.warning(
            f"Very little text extracted from {path.name} ({char_count} chars). "
            "The PDF may be image-based. Consider running OCR."
        )

    logger.info(f"Extracted {char_count} characters from {path.name}")
    return result


def get_document_summary(extraction_result: dict) -> str:
    """
    Returns a brief summary string about the extraction for logging/debugging.
    """
    pages = extraction_result.get("pages", [])
    total_chars = len(extraction_result.get("full_text", ""))
    tables_count = sum(len(p.get("tables", [])) for p in pages)
    return (
        f"Source: {extraction_result['source']} | "
        f"Pages: {len(pages)} | "
        f"Characters: {total_chars} | "
        f"Tables found: {tables_count}"
    )
