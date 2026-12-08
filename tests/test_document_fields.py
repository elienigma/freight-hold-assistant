from src.ingestion.document_fields import (
    extract_fields,
    identify_document,
    extract_number,
)


def test_number_normalization():

    assert extract_number("23,175.1") == "23175.1"


def test_bl_fields():

    text = (
        "BILL OF LADING\n"
        "CONSIGNEE\n"
        "Example Sdn Bhd\n"
        "PACKAGES\n"
        "100 CARTONS\n"
        "GROSS WEIGHT\n"
        "10,500.5 KGS\n"
        "Description of goods: Electronic parts\n"
    )

    result = extract_fields(text, "synthetic_bl.pdf")

    assert result["document_type"] == "bill_of_lading"
    assert result["consignee"] == "Example Sdn Bhd"
    assert result["quantity"] == "100"
    assert result["quantity_unit"] == "cartons"
    assert result["weight_kg"] == "10500.5"
    assert result["description"] == "Electronic parts"


def test_packing_list_fields():

    text = (
        "PACKING LIST\n"
        "CONSIGNEE\n"
        "Example Sdn Bhd\n"
        "INVOICE REF.\n"
        "SYN-001\n"
        "TOTAL: 100 cartons   "
        "Net 9,500.0 kg   "
        "Gross 10,500.5 kg   25.00 CBM\n"
    )

    result = extract_fields(text, "synthetic_pl.pdf")

    assert result["quantity"] == "100"
    assert result["quantity_unit"] == "cartons"
    assert result["weight_kg"] == "10500.5"
    assert result["net_weight_kg"] == "9500.0"
    assert result["invoice_reference"] == "SYN-001"


def test_invoice_fields():

    text = (
        "COMMERCIAL INVOICE\n"
        "INVOICE NO.\n"
        "SYN-001\n"
        "BUYER\n"
        "Example Sdn Bhd\n"
        "Description\n"
        "Qty\n"
        "Unit USD\n"
        "Amount USD\n"
        "Electronic parts\n"
        "1,000\n"
        "2.00\n"
        "2,000.00\n"
        "TOTAL (CIF): USD 2,000.00\n"
    )

    result = extract_fields(text, "synthetic_inv.pdf")

    assert result["buyer"] == "Example Sdn Bhd"
    assert result["consignee"] is None
    assert result["quantity"] == "1000"
    assert result["quantity_unit"] == "unspecified_items"


def test_k1_fields():

    text = (
        "CUSTOMS DECLARATION FORM K1\n"
        "IMPORTER\n"
        "Example Sdn Bhd\n"
        "DESCRIPTION\n"
        "Electronic parts\n"
        "QUANTITY\n"
        "1,000\n"
    )

    result = extract_fields(text, "synthetic_k1.pdf")

    assert result["importer"] == "Example Sdn Bhd"
    assert result["quantity"] == "1000"
    assert result["quantity_unit"] == "unspecified_declared"


def test_k2_fields():

    text = (
        "CUSTOMS DECLARATION FORM K2\n"
        "EXPORTER\n"
        "Example Sdn Bhd\n"
        "QUANTITY\n"
        "500\n"
    )

    result = extract_fields(text, "synthetic_k2.pdf")

    assert result["exporter"] == "Example Sdn Bhd"
    assert result["consignee"] is None


def test_restricted_document_not_extracted():

    assert extract_fields(
        "PASSPORT\nSynthetic identity document",
        "synthetic_identity.pdf",
    ) is None


def test_empty_document():

    assert identify_document("") is None


def test_extracted_fields_require_review():

    result = extract_fields(
        "BILL OF LADING\n",
        "synthetic_bl.pdf",
    )

    assert result["verified"] is False
    assert result["review_required"] is True
