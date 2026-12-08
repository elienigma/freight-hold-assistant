from src.services.discrepancies import (
    compare_documents,
    normalize_company,
)


def documents(weight=10000, quantity=100,
              consignee="Example Sdn Bhd"):

    return [
        {
            "source": "BL",
            "consignee": "Example Sdn. Bhd.",
            "weight_kg": 10000,
            "quantity": 100,
        },
        {
            "source": "Invoice",
            "consignee": consignee,
            "weight_kg": weight,
            "quantity": quantity,
        },
    ]


def test_company_punctuation():

    assert normalize_company(
        "Example Sdn. Bhd."
    ) == normalize_company(
        "Example Sdn Bhd"
    )


def test_identical_documents():

    result = compare_documents(documents())

    assert result["status"] == (
        "no_discrepancies_detected"
    )


def test_weight_within_tolerance():

    result = compare_documents(
        documents(weight=10050)
    )

    assert not result["discrepancies"]


def test_weight_mismatch():

    result = compare_documents(
        documents(weight=10300)
    )

    assert result["discrepancies"][0]["field"] == (
        "weight_kg"
    )


def test_quantity_mismatch():

    result = compare_documents(
        documents(quantity=95)
    )

    assert result["discrepancies"][0]["field"] == (
        "quantity"
    )


def test_consignee_mismatch():

    result = compare_documents(
        documents(consignee="Different Company")
    )

    assert result["discrepancies"][0]["field"] == (
        "consignee"
    )


def test_missing_evidence():

    result = compare_documents([])

    assert result["status"] == (
        "insufficient_evidence"
    )


def test_manual_review_required():

    result = compare_documents(documents())

    assert result["manual_review_required"] is True
