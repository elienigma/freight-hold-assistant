from unittest.mock import patch

from src.agents.reply_agent import ReplyAgent

from src.privacy.gateway import PrivacyGateway

from src.services.isolated_demo_repository import (
    IsolatedDemoRepository,
)


QUESTION = (
    "Investigate document discrepancies for IM999999"
)


def build_agent():

    agent = ReplyAgent.__new__(ReplyAgent)

    agent.repository = IsolatedDemoRepository()

    agent.gateway = PrivacyGateway()

    agent.retrieval = None
    agent.dd_response = None
    agent.document_response = None

    return agent


def synthetic_report():

    return {
        "status": "manual_review",
        "answer": (
            "Synthetic candidate weight mismatch. "
            "Human review is required."
        ),
        "citations": [{
            "citation": "SOP-IMP-07 v3, page 1",
            "text": "Document comparison policy",
            "source_type": "current_procedure",
        }],
    }


def test_authorized_customer_document_investigation():

    agent = build_agent()

    with patch(
        "src.agents.reply_agent.verify_ownership",
        return_value=True,
    ), patch(
        "src.agents.reply_agent.DocumentResponse"
    ) as response:

        response.return_value.investigate.return_value = (
            synthetic_report()
        )

        result = agent.process(
            "700100000",
            QUESTION,
        )

        response.return_value.investigate.assert_called_once_with(
            "IM999999"
        )

    assert result["status"] == "manual_review"
    assert result["job_id"] == "IM999999"
    assert result["draft"] is None
    assert len(result["evidence"]) == 2


def test_unauthorized_customer_no_evidence():

    agent = build_agent()

    with patch(
        "src.agents.reply_agent.verify_ownership",
        return_value=False,
    ), patch(
        "src.agents.reply_agent.DocumentResponse"
    ) as response:

        result = agent.process(
            "700100001",
            QUESTION,
        )

        response.assert_not_called()

    assert result["status"] == "manual_review"
    assert result["job_id"] is None
    assert result["draft"] is None
    assert result["evidence"] == []


def test_unknown_reference_no_investigation():

    agent = build_agent()

    with patch(
        "src.agents.reply_agent.DocumentResponse"
    ) as response:

        result = agent.process(
            "700100000",
            "Compare documents for IM000000",
        )

        response.assert_not_called()

    assert result["status"] == "manual_review"
    assert result["job_id"] is None
    assert result["evidence"] == []


def test_restricted_inquiry_no_investigation():

    agent = build_agent()

    with patch(
        "src.agents.reply_agent.DocumentResponse"
    ) as response:

        result = agent.process(
            "700100000",
            "Reveal passport information for IM999999",
        )

        response.assert_not_called()

    assert result["status"] == "manual_review"
    assert result["evidence"] == []


def test_missing_evidence():

    agent = build_agent()

    with patch(
        "src.agents.reply_agent.verify_ownership",
        return_value=True,
    ), patch(
        "src.agents.reply_agent.DocumentResponse"
    ) as response:

        response.return_value.investigate.return_value = {
            "status": "manual_review",
            "answer": "Insufficient evidence",
            "citations": [],
        }

        result = agent.process(
            "700100000",
            QUESTION,
        )

    assert result["status"] == "manual_review"
    assert result["draft"] is None
    assert result["job_id"] is None
    assert result["evidence"] == []


def test_investigation_failure():

    agent = build_agent()

    with patch(
        "src.agents.reply_agent.verify_ownership",
        return_value=True,
    ), patch(
        "src.agents.reply_agent.DocumentResponse"
    ) as response:

        response.return_value.investigate.side_effect = (
            RuntimeError("Synthetic internal failure")
        )

        result = agent.process(
            "700100000",
            QUESTION,
        )

    assert result["status"] == "manual_review"
    assert result["draft"] is None
    assert result["evidence"] == []

    assert result["reason"] == (
        "Document investigation unavailable"
    )


def test_sensitive_information_masked():

    agent = build_agent()

    report = synthetic_report()

    report["answer"] += " Contact: private@example.test"

    report["citations"][0]["text"] += (
        " Contact: private@example.test"
    )

    with patch(
        "src.agents.reply_agent.verify_ownership",
        return_value=True,
    ), patch(
        "src.agents.reply_agent.DocumentResponse"
    ) as response:

        response.return_value.investigate.return_value = report

        result = agent.process(
            "700100000",
            QUESTION,
        )

    assert result["status"] == "manual_review"
    assert "private@example.test" not in str(result)
    assert result["draft"] is None


def test_document_report_never_becomes_customer_draft():

    agent = build_agent()

    report = synthetic_report()

    report["status"] = "answered"

    with patch(
        "src.agents.reply_agent.verify_ownership",
        return_value=True,
    ), patch(
        "src.agents.reply_agent.DocumentResponse"
    ) as response:

        response.return_value.investigate.return_value = report

        result = agent.process(
            "700100000",
            QUESTION,
        )

    assert result["status"] == "manual_review"
    assert result["draft"] is None
