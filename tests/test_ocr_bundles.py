from src.ingestion.ocr_bundles import (
    evaluate_bundle,
)


BL = (
    "BILL OF LADING\n"
    "Synthetic shipment reference IM999999"
)

PL = (
    "PACKING LIST\n"
    "Synthetic shipment reference IM999999"
)


def matcher(text):

    return [
        reference
        for reference in (
            "IM999999",
            "IM999998",
        )
        if reference in text
    ]


def test_valid_bundle():

    result = evaluate_bundle(
        [{"text": BL}, {"text": PL}],
        matcher,
    )

    assert result["status"] == "linked"
    assert result["job_references"] == [
        "IM999999"
    ]


def test_restricted_page_blocks_bundle():

    result = evaluate_bundle(
        [
            {"text": BL},
            {"text": "PASSPORT\nSynthetic identity"},
        ],
        matcher,
    )

    assert result["status"] == "restricted"
    assert result["job_references"] == []


def test_unclassified_page_blocks_bundle():

    result = evaluate_bundle(
        [
            {"text": BL},
            {
                "text": (
                    "UNKNOWN DOCUMENT\n"
                    "Synthetic information requiring review"
                )
            },
        ],
        matcher,
    )

    assert result["status"] == "manual_review"


def test_unreadable_page_blocks_bundle():

    result = evaluate_bundle(
        [{"text": BL}, {"text": "ABC"}],
        matcher,
    )

    assert result["status"] == "manual_review"


def test_conflicting_references():

    result = evaluate_bundle(
        [
            {"text": BL},
            {
                "text": PL.replace(
                    "IM999999",
                    "IM999998",
                )
            },
        ],
        matcher,
    )

    assert result["status"] == "ambiguous"


def test_no_reference():

    result = evaluate_bundle(
        [{"text": BL}],
        lambda text: [],
    )

    assert result["status"] == "no_reference"


def test_empty_bundle():

    result = evaluate_bundle([], matcher)

    assert result["status"] == "manual_review"


def test_privacy_controls():

    result = evaluate_bundle(
        [{"text": BL}],
        matcher,
    )

    assert result["ai_eligible"] is False
    assert result["review_required"] is True
    assert "text" not in result
    assert "pages" not in result
