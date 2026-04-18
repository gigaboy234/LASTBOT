from __future__ import annotations

import re
from pathlib import Path

import fitz


def clean_text(text: str) -> str:
    text = text.replace('\xa0', ' ')
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def extract_pdf_pages(pdf_path: Path) -> list[dict]:
    if not pdf_path.exists():
        raise FileNotFoundError(f'PDF file not found: {pdf_path}')

    pages: list[dict] = []
    doc = fitz.open(pdf_path)

    try:
        for page_index, page in enumerate(doc):
            text = page.get_text('text', sort=True)
            text = clean_text(text)
            if text:
                pages.append(
                    {
                        'page': page_index + 1,
                        'text': text,
                    }
                )
    finally:
        doc.close()

    return pages