#!/usr/bin/env python3

"""
extract_text.py — Extract text from an image file using EasyOCR.

Usage:
    uv run extract_text.py
"""

from __future__ import annotations

import sys

import easyocr


IMAGE_PATH = r"C:\Users\DELL\Downloads\gem-automation\gem-automation\captcha.png"


def extract_text_from_image(
    image_path: str,
    languages: list[str] | None = None
) -> str:
    """
    Run OCR on the given image and return all detected text
    as a single newline-joined string.
    """

    reader = easyocr.Reader(languages or ["en"])

    results = reader.readtext(
        image_path,
        detail=0
    )

    extracted_text = "\n".join(results)

    return extracted_text


def main() -> int:
    extracted_text = extract_text_from_image(IMAGE_PATH)

    print("Extracted text:")
    print(extracted_text)

    return 0


if __name__ == "__main__":
    sys.exit(main())