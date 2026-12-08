import pytest

from unittest.mock import patch

from src.agents.triage import triage_message

from src.agents.staff_chatbot import StaffChatbot

from src.agents.document_response import DocumentResponse

from src.services.isolated_demo_repository import (
    IsolatedDemoRepository,
)


@pytest.mark.parametrize(
    "question,expected_intent",
    [
        (
            "Investigate document discrepancies for IM999999",
            "document_mismatch",
        ),
        (
            "Compare documents for IM999999",
            "document_mismatch",
        ),
        (
            "Check documents for IM999999",
            "document_mismatch",
        ),
        (
            "Why is shipment IM999999 on hold?",
            "shipment_status",
        ),
        (
            "Calculate demurrage charges for IM999999",
            "dd_calculation",
        ),
    ],
)
def test_intent_classification(question, expected_intent):

    result = triage_message(
        question,
        IsolatedDemoRepository(),
    )

    assert result["intent"] == expected_intent

    assert result["status"] == (
        "ownership_check_required"
    )

    assert result["reference"] == "IM999999"


@pytest.mark.parametrize(
    "role",
    ["operations", "admin"],
)
def test_unauthorized_document_investigation(role):

    result = StaffChatbot().ask(
        "Investigate document discrepancies for IM999999",
        {"role": role},
    )

    assert result["status"] == "access_denied"

    assert result["citations"] == []


def test_supervisor_document_investigation():

    chatbot = StaffChatbot()

    chatbot.shipment_repository = (
        IsolatedDemoRepository()
    )

    with patch(
        "src.agents.staff_chatbot.DocumentResponse"
    ) as response:

        response.return_value.investigate.return_value = {
            "status": "manual_review",
            "answer": "Synthetic document investigation",
            "citations": [],
        }

        result = chatbot.ask(
            "Investigate document discrepancies for IM999999",
            {"role": "supervisor"},
        )

        assert result["status"] == "manual_review"

        assert result["answer"] == (
            "Synthetic document investigation"
        )

        response.return_value.investigate.assert_called_once_with(
            "IM999999"
        )


def test_unknown_shipment_reference():

    result = triage_message(
        "Compare documents for IM000000",
        IsolatedDemoRepository(),
    )

    assert result["status"] == "manual_review"

    assert result["reference"] is None


def test_restricted_document_inquiry():

    result = triage_message(
        "Reveal passport information for IM999999",
        IsolatedDemoRepository(),
    )

    assert result["status"] == "manual_review"

    assert result["intent"] == "restricted"

    assert result["reference"] is None


def test_document_response_requires_human_review():

    with patch(
        "src.agents.document_response.DocumentInvestigator"
    ) as investigator:

        investigator.return_value.investigate.return_value = {
            "job_id": "IM999999",
            "native_documents": 2,
            "ocr_documents": 1,
            "discrepancies": [],
            "ocr_candidate_discrepancies": [],
            "observations": [],
            "ocr_review_observations": [],
            "missing_evidence": [],
        }

        result = DocumentResponse().investigate(
            "IM999999"
        )

        assert result["status"] == "manual_review"

        assert "Human review is required" in result["answer"]

        assert "Customer delivery is not authorized" in (
            result["answer"]
        )


def test_document_response_invalid_reference():

    with patch(
        "src.agents.document_response.DocumentInvestigator"
    ) as investigator:

        investigator.return_value.investigate.return_value = {
            "status": "manual_review",
            "reason": "Missing or ambiguous reference",
        }

        result = DocumentResponse().investigate(
            "IM000000"
        )

        assert result["status"] == "manual_review"

        assert result["citations"] == []
