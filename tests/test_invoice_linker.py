from src.ingestion.invoice_linker import (
    link_invoice_records,
)


def make_data():

    records = [
        {
            "source": "synthetic_invoice.pdf",
            "link_status": "unlinked",
            "job_references": [],
        },
        {
            "source": "synthetic_packing.pdf",
            "link_status": "linked",
            "job_references": ["IM999999"],
        },
    ]

    extracted = {
        "synthetic_invoice.pdf": [
            {
                "document_type": "invoice",
                "invoice_reference": "SYN-001",
            }
        ],
        "synthetic_packing.pdf": [
            {
                "document_type": "packing_list",
                "invoice_reference": "SYN-001",
            }
        ],
    }

    return records, extracted


def test_unique_invoice_link():

    records, extracted = make_data()

    result = link_invoice_records(
        records, extracted
    )

    assert result["invoices_linked"] == 1
    assert records[0]["link_status"] == "linked"

    assert records[0]["job_references"] == [
        "IM999999"
    ]


def test_missing_reference():

    records, extracted = make_data()

    extracted["synthetic_invoice.pdf"][0][
        "invoice_reference"
    ] = None

    link_invoice_records(records, extracted)

    assert records[0]["link_status"] == "unlinked"


def test_different_reference():

    records, extracted = make_data()

    extracted["synthetic_packing.pdf"][0][
        "invoice_reference"
    ] = "SYN-002"

    link_invoice_records(records, extracted)

    assert records[0]["link_status"] == "unlinked"


def test_ambiguous_packing_list():

    records, extracted = make_data()

    records[1]["link_status"] = "ambiguous"

    records[1]["job_references"] = [
        "IM999999",
        "IM999998",
    ]

    link_invoice_records(records, extracted)

    assert records[0]["link_status"] == "unlinked"


def test_duplicate_invoice_reference():

    records, extracted = make_data()

    records.append({
        "source": "duplicate_invoice.pdf",
        "link_status": "unlinked",
        "job_references": [],
    })

    extracted["duplicate_invoice.pdf"] = [
        {
            "document_type": "invoice",
            "invoice_reference": "SYN-001",
        }
    ]

    link_invoice_records(records, extracted)

    assert records[0]["link_status"] == "unlinked"
    assert records[2]["link_status"] == "unlinked"


def test_existing_association_preserved():

    records, extracted = make_data()

    records[0]["link_status"] = "linked"

    records[0]["job_references"] = [
        "IM999998"
    ]

    link_invoice_records(records, extracted)

    assert records[0]["job_references"] == [
        "IM999998"
    ]


def test_privacy_and_review_required():

    records, extracted = make_data()

    link_invoice_records(records, extracted)

    assert records[0]["ai_eligible"] is False
    assert records[0]["review_required"] is True
    assert records[0]["association_verified"] is False


def test_idempotent_linking():

    records, extracted = make_data()

    first = link_invoice_records(
        records, extracted
    )

    second = link_invoice_records(
        records, extracted
    )

    assert first["invoices_linked"] == 1
    assert second["invoices_linked"] == 0


def test_duplicate_packing_reference():

    records, extracted = make_data()

    records.append({
        "source": "duplicate_packing.pdf",
        "link_status": "linked",
        "job_references": ["IM999998"],
    })

    extracted["duplicate_packing.pdf"] = [
        {
            "document_type": "packing_list",
            "invoice_reference": "SYN-001",
        }
    ]

    link_invoice_records(records, extracted)

    assert records[0]["link_status"] == "unlinked"
