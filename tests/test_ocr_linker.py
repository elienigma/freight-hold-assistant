from src.ingestion.ocr_linker import (
    classify_ocr_text,
)


def test_bill_of_lading():

    text = (
        "BILL OF LADING\n"
        "Synthetic shipment reference IM999999"
    )

    assert classify_ocr_text(text) == (
        "bill_of_lading"
    )


def test_invoice():

    text = (
        "COMMERCIAL INVOICE\n"
        "Synthetic commercial invoice document"
    )

    assert classify_ocr_text(text) == "invoice"


def test_packing_list():

    text = (
        "PACKING LIST\n"
        "Synthetic shipment packing information"
    )

    assert classify_ocr_text(text) == "packing_list"


def test_passport_restricted():

    assert classify_ocr_text(
        "PASSPORT\nSynthetic identity document"
    ) == "restricted"


def test_mykad_restricted():

    assert classify_ocr_text(
        "MYKAD\nSynthetic identity document"
    ) == "restricted"


def test_identity_number_restricted():

    assert classify_ocr_text(
        "Synthetic record 000000-00-0000"
    ) == "restricted"


def test_insufficient_text():

    assert classify_ocr_text("ABC") == (
        "insufficient_text"
    )


def test_unknown_document():

    assert classify_ocr_text(
        "UNKNOWN DOCUMENT\n"
        "Synthetic information requiring manual review"
    ) == "unclassified"


def test_restricted_content_overrides_title():

    text = (
        "COMMERCIAL INVOICE\n"
        "Attached passport information"
    )

    assert classify_ocr_text(text) == "restricted"


def test_embedded_title_not_trusted():

    text = (
        "UNKNOWN DOCUMENT\n"
        "BILL OF LADING\n"
        "Synthetic shipment information"
    )

    assert classify_ocr_text(text) == "unclassified"
