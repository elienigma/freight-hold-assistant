from unittest.mock import patch

import pytest

from fastapi import HTTPException

from src.agents.staff_chatbot import StaffChatbot

from src.retrieval.case_extraction import (
    extract_sections,
    sanitize_passage,
)

from src.retrieval.case_safety import exclusion_reason

from src.retrieval.case_viewer import (
    get_approved_case_passage,
)

from src.main import view_historical_source


SAFE_PASSAGE = {
    "case_id": "CC-2099-001",
    "page": 1,
    "section": 3,
    "heading": "Cause found",
    "text": "Import permit approval was delayed.",
    "citation": "CC-2099-001, page 1, section 3",
    "source_type": "historical_case",
    "authoritative_policy": False,
    "current_shipment_evidence": False,
}


def test_customer_question_excluded():

    text = (
        "1. Customer question\n"
        "Private customer information\n"
        "2. What happened\n"
        "The shipment was delayed by customs.\n"
    )

    results = extract_sections(text)

    assert len(results) == 1
    assert results[0]["section"] == 2
    assert "Private customer" not in results[0]["text"]


def test_shipment_reference_masked():

    result = sanitize_passage(
        "Shipment IM999999 was delayed."
    )

    assert "IM999999" not in result
    assert "[REFERENCE]" in result


def test_contact_information_excluded():

    passage = {
        **SAFE_PASSAGE,
        "text": "Contact Demo Person on [PHONE].",
    }

    assert exclusion_reason(passage) == (
        "contact_information"
    )


def test_unverified_outcome_excluded():

    passage = {
        **SAFE_PASSAGE,
        "section": 5,
    }

    assert exclusion_reason(passage) == (
        "unverified_historical_outcome"
    )


def test_unauthorized_action_excluded():

    passage = {
        **SAFE_PASSAGE,
        "text": "Waiver granted without approval.",
    }

    assert exclusion_reason(passage) == (
        "unreliable_historical_action"
    )


def test_safe_passage_accepted():

    assert exclusion_reason(SAFE_PASSAGE) is None


@pytest.mark.parametrize("section", [1, 5, 6])
def test_restricted_sections_unavailable(section):

    assert get_approved_case_passage(
        "CC-2099-001",
        1,
        section,
    ) is None


def test_invalid_case_id():

    assert get_approved_case_passage(
        "../private",
        1,
        3,
    ) is None


def test_approved_source_available():

    with patch(
        "src.retrieval.case_viewer.load_safe_passages",
        return_value=([SAFE_PASSAGE], {}),
    ):

        result = get_approved_case_passage(
            "CC-2099-001",
            1,
            3,
        )

    assert result["text"] == SAFE_PASSAGE["text"]
    assert result["authoritative_policy"] is False
    assert result["current_shipment_evidence"] is False


def test_admin_chatbot_denied():

    result = StaffChatbot().ask(
        "Show historical cases about permits",
        {"id": 1, "role": "admin"},
    )

    assert result["status"] == "access_denied"


def test_unauthenticated_source_denied():

    with patch(
        "src.main.current_user",
        return_value=None,
    ):

        with pytest.raises(HTTPException) as error:

            view_historical_source(
                None, "CC-2099-001", 1, 3
            )

    assert error.value.status_code == 401


def test_admin_source_denied():

    with patch(
        "src.main.current_user",
        return_value={"id": 1, "role": "admin"},
    ):

        with pytest.raises(HTTPException) as error:

            view_historical_source(
                None, "CC-2099-001", 1, 3
            )

    assert error.value.status_code == 403


def test_authorized_source_response():

    with patch(
        "src.main.current_user",
        return_value={
            "id": 1,
            "role": "supervisor",
        },
    ), patch(
        "src.main.get_approved_case_passage",
        return_value=SAFE_PASSAGE,
    ):

        response = view_historical_source(
            None, "CC-2099-001", 1, 3
        )

    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-store"
    assert b"Not current company policy" in response.body


def test_unapproved_source_returns_404():

    with patch(
        "src.main.current_user",
        return_value={
            "id": 1,
            "role": "operations",
        },
    ), patch(
        "src.main.get_approved_case_passage",
        return_value=None,
    ):

        with pytest.raises(HTTPException) as error:

            view_historical_source(
                None, "CC-2099-001", 1, 3
            )

    assert error.value.status_code == 404
