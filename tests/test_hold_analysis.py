from pathlib import Path

from src.ingestion.document_index import (
    classify_document,
)

from src.services.hold_analysis import (
    analyze_shipment,
)

from src.services.shipments import (
    ShipmentRepository,
)


def sample_shipment():

    return {
        "job": {
            "job_id": "IM260999",
            "status": "HLD",
        },
        "customs": [],
        "permits": [],
        "containers": [],
        "tracker": [],
    }


def test_restricted_passport():

    assert classify_document(
        Path("passport_copy.pdf")
    ) == "restricted"


def test_restricted_nric():

    assert classify_document(
        Path("customer_nric.pdf")
    ) == "restricted"


def test_invoice_classification():

    assert classify_document(
        Path("IM260999_invoice.pdf")
    ) == "invoice"


def test_email_classification():

    assert classify_document(
        Path("IM260999_message.eml")
    ) == "email"


def test_customs_hold():

    shipment = sample_shipment()

    shipment["customs"] = [{
        "CUSSTATUS": "HOLD",
        "FORMNO": "TEST123",
    }]

    result = analyze_shipment(shipment)

    assert result["analysis_status"] == (
        "candidate_causes_found"
    )

    assert result["findings"][0]["category"] == (
        "customs"
    )


def test_pending_permit():

    shipment = sample_shipment()

    shipment["permits"] = [{
        "STATUS": "PENDING",
        "PRMNO": "TEST456",
    }]

    result = analyze_shipment(shipment)

    assert result["findings"][0]["category"] == (
        "permit"
    )


def test_missing_evidence():

    result = analyze_shipment(
        sample_shipment()
    )

    assert result["analysis_status"] == (
        "insufficient_evidence"
    )

    assert result["manual_review_required"]


def test_customer_reply_blocked():

    result = analyze_shipment(
        sample_shipment()
    )

    assert not result["customer_reply_allowed"]


