import pymupdf as fitz

from src.ingestion.documents import (
    extract_pdf,
    extract_email,
    extract_text,
)


def test_pdf_extraction(tmp_path):
    path = tmp_path / "sample.pdf"

    document = fitz.open()
    page = document.new_page()

    page.insert_text(
        (50, 50),
        "Synthetic shipment document for testing extraction."
    )

    document.save(path)
    document.close()

    result = extract_pdf(path)

    assert len(result) == 1
    assert result[0]["method"] == "native_text"
    assert "Synthetic shipment" in result[0]["text"]


def test_email_extraction(tmp_path):
    path = tmp_path / "sample.eml"

    path.write_text(
        "From: test@example.com\n"
        "To: receiver@example.com\n"
        "Subject: Shipment status\n"
        "\n"
        "Please check the container status.",
        encoding="utf-8",
    )

    result = extract_email(path)

    assert result["subject"] == "Shipment status"
    assert "container status" in result["body"]


def test_text_extraction(tmp_path):
    path = tmp_path / "sample.txt"

    path.write_text(
        "Synthetic shipment record",
        encoding="utf-8",
    )

    assert extract_text(path) == "Synthetic shipment record"
