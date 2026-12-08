from src.services.document_comparison import (
    compare_shipment_documents,
    normalize_unit,
)


def make_documents():

    return [
        {
            "source": "synthetic_bl.pdf",
            "page": 1,
            "document_type": "bill_of_lading",
            "consignee": "Example Sdn. Bhd.",
            "weight_kg": "10000",
            "quantity": "100",
            "quantity_unit": "cartons",
            "description": "Electronic components",
        },
        {
            "source": "synthetic_pl.pdf",
            "page": 1,
            "document_type": "packing_list",
            "consignee": "Example Sdn Bhd",
            "weight_kg": "10000",
            "quantity": "100",
            "quantity_unit": "ctns",
            "description": "Electronic components",
        },
    ]


def test_unit_normalization():

    assert normalize_unit("CTNS") == "cartons"
    assert normalize_unit("PCS") == "pieces"
    assert normalize_unit("unspecified_items") is None


def test_matching_documents():

    result = compare_shipment_documents(
        make_documents()
    )

    assert result["status"] == (
        "no_discrepancies_detected"
    )

    assert result["comparison_count"] == 3
    assert result["discrepancies"] == []


def test_consignee_mismatch():

    documents = make_documents()

    documents[1]["consignee"] = "Different Company"

    result = compare_shipment_documents(documents)

    assert len(result["discrepancies"]) == 1

    assert result["discrepancies"][0]["field"] == (
        "consignee"
    )


def test_weight_within_tolerance():

    documents = make_documents()

    documents[1]["weight_kg"] = "10050"

    result = compare_shipment_documents(documents)

    assert result["discrepancies"] == []


def test_weight_above_tolerance():

    documents = make_documents()

    documents[1]["weight_kg"] = "10500"

    result = compare_shipment_documents(documents)

    assert result["discrepancies"][0]["field"] == (
        "weight_kg"
    )


def test_exact_weight_tolerance():

    documents = make_documents()

    documents[1]["weight_kg"] = "9900"

    result = compare_shipment_documents(documents)

    assert result["discrepancies"] == []


def test_quantity_mismatch():

    documents = make_documents()

    documents[1]["quantity"] = "95"

    result = compare_shipment_documents(documents)

    assert result["discrepancies"][0]["field"] == (
        "quantity"
    )


def test_incompatible_quantity_units():

    documents = make_documents()

    documents[1]["quantity"] = "1000"
    documents[1]["quantity_unit"] = "pieces"

    result = compare_shipment_documents(documents)

    assert result["discrepancies"] == []

    assert any(
        item["field"] == "quantity"
        for item in result["observations"]
    )


def test_unknown_quantity_units():

    documents = make_documents()

    documents[0]["quantity_unit"] = "unknown"
    documents[1]["quantity_unit"] = "unknown"

    result = compare_shipment_documents(documents)

    assert not any(
        item["field"] == "quantity"
        for item in result["comparisons"]
    )


def test_different_descriptions():

    documents = make_documents()

    documents[1]["description"] = "Electrical parts"

    result = compare_shipment_documents(documents)

    assert result["discrepancies"] == []

    assert any(
        item["field"] == "description"
        for item in result["observations"]
    )


def test_invalid_weight():

    documents = make_documents()

    documents[1]["weight_kg"] = "NaN"

    result = compare_shipment_documents(documents)

    assert "Invalid weight value" in (
        result["missing_evidence"]
    )


def test_negative_quantity():

    documents = make_documents()

    documents[1]["quantity"] = "-100"

    result = compare_shipment_documents(documents)

    assert "Invalid quantity value" in (
        result["missing_evidence"]
    )


def test_empty_documents():

    result = compare_shipment_documents([])

    assert result["status"] == "manual_review"
    assert result["comparison_count"] == 0
    assert len(result["missing_evidence"]) == 3


def test_source_citations():

    documents = make_documents()

    documents[1]["weight_kg"] = "11000"

    result = compare_shipment_documents(documents)

    discrepancy = result["discrepancies"][0]

    assert discrepancy["source_a"] == (
        "synthetic_bl.pdf"
    )

    assert discrepancy["source_b"] == (
        "synthetic_pl.pdf"
    )

    assert discrepancy["policy"] == (
        "SOP-IMP-07 v3, page 1"
    )

    assert discrepancy["verified"] is False


def test_customer_delivery_blocked():

    result = compare_shipment_documents(
        make_documents()
    )

    assert result["manual_review_required"] is True

    assert result["customer_reply_allowed"] is False
