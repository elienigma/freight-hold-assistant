from unittest.mock import Mock

from src.agents.reply_agent import ReplyAgent


def setup_agent(monkeypatch, authorized=True):

    monkeypatch.setattr(
        "src.agents.reply_agent.ShipmentRepository",
        Mock(),
    )

    agent = ReplyAgent()

    agent.repository = Mock()

    agent.repository.get_shipment.return_value = {
        "job": {
            "job_id": "EX999999",
            "customer": "Synthetic Customer",
        }
    }

    monkeypatch.setattr(
        "src.agents.reply_agent.triage_message",
        lambda message, repository: {
            "status": "ownership_check_required",
            "intent": "dd_calculation",
            "reference": "EX999999",
        },
    )

    monkeypatch.setattr(
        "src.agents.reply_agent.verify_ownership",
        lambda chat_id, shipment: authorized,
    )

    agent.dd_response = Mock()

    agent.dd_response.investigate.return_value = {
        "status": "answered",
        "answer": (
            "Calculated D&D: RM 2640.00\n"
            "Financial responsibility is not confirmed."
        ),
        "citations": [
            {
                "citation": "Synthetic tariff record",
                "text": "Synthetic calculation evidence",
                "source_type": "tariff_record",
            }
        ],
    }

    return agent


def test_authorized_dd_investigation(monkeypatch):

    agent = setup_agent(monkeypatch)

    result = agent.process(
        "999999999999",
        "Calculate D&D for EX999999",
    )

    assert result["status"] == "manual_review"
    assert result["job_id"] == "EX999999"
    assert result["draft"] is None
    assert len(result["evidence"]) == 2

    agent.dd_response.investigate.assert_called_once_with(
        "EX999999"
    )


def test_unauthorized_dd_investigation(monkeypatch):

    agent = setup_agent(
        monkeypatch,
        authorized=False,
    )

    result = agent.process(
        "999999999999",
        "Calculate D&D for EX999999",
    )

    assert result["status"] == "manual_review"
    assert result["job_id"] is None
    assert result["draft"] is None
    assert result["evidence"] == []

    agent.dd_response.investigate.assert_not_called()


def test_dd_insufficient_evidence(monkeypatch):

    agent = setup_agent(monkeypatch)

    agent.dd_response.investigate.return_value = {
        "status": "manual_review",
        "answer": "Insufficient evidence",
        "citations": [],
    }

    result = agent.process(
        "999999999999",
        "Calculate D&D for EX999999",
    )

    assert result["status"] == "manual_review"
    assert result["draft"] is None
    assert result["evidence"] == []


def test_dd_service_failure(monkeypatch):

    agent = setup_agent(monkeypatch)

    agent.dd_response.investigate.side_effect = (
        RuntimeError("Private internal error")
    )

    result = agent.process(
        "999999999999",
        "Calculate D&D for EX999999",
    )

    assert result["status"] == "manual_review"
    assert result["job_id"] is None
    assert result["draft"] is None
    assert result["evidence"] == []
    assert "Private internal error" not in str(result)


def test_dd_no_automatic_draft(monkeypatch):

    agent = setup_agent(monkeypatch)

    result = agent.process(
        "999999999999",
        "Calculate D&D for EX999999",
    )

    assert result["draft"] is None
    assert result["status"] != "pending_review"


def test_dd_evidence_privacy(monkeypatch):

    agent = setup_agent(monkeypatch)

    agent.dd_response.investigate.return_value = {
        "status": "answered",
        "answer": "Contact: private@example.com",
        "citations": [],
    }

    result = agent.process(
        "999999999999",
        "Calculate D&D for EX999999",
    )

    assert "private@example.com" not in str(result)
