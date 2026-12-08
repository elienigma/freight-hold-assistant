from pathlib import Path
from email import policy
from email.parser import BytesParser

import pymupdf as fitz
import pytesseract

from PIL import Image


def extract_pdf(path):
    pages = []

    with fitz.open(path) as document:
        for number, page in enumerate(document, start=1):
            text = page.get_text().strip()
            method = "native_text"

            if len(text) < 40:
                pixmap = page.get_pixmap(dpi=200)

                image = Image.frombytes(
                    "RGB",
                    (pixmap.width, pixmap.height),
                    pixmap.samples,
                )

                text = pytesseract.image_to_string(
                    image,
                    lang="eng+msa",
                    timeout=60,
                ).strip()

                method = "ocr"

            pages.append({
                "page": number,
                "method": method,
                "text": text,
            })

    return pages


def extract_email(path):
    with open(path, "rb") as file:
        message = BytesParser(
            policy=policy.default
        ).parse(file)

    body = message.get_body(
        preferencelist=("plain",)
    )

    return {
        "subject": str(message.get("Subject", "")),
        "sender": str(message.get("From", "")),
        "recipient": str(message.get("To", "")),
        "date": str(message.get("Date", "")),
        "body": body.get_content() if body else "",
    }


def extract_text(path):
    return Path(path).read_text(
        encoding="utf-8-sig",
        errors="replace",
    )
