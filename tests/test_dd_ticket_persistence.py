import json

from unittest.mock import Mock

import pytest

import src.database as database

from src.services.tickets import (
    create_processed_ticket,
    get_ticket,
    approve_ticket,
)

from src.services.auth import create_user


@pytest.fixture
def environment(tmp_path, monkeypatch):

    monkeypatch.setattr(
        database,
        "DATABASE_PATH",
        tmp_path / "test_freight.db",
    )

    database.initialize()

    operator_id = create_user(
        "test_operator",
        "SyntheticPassword123!",
        "operator@example.test",
        "operations",
    )

    operator = {
        "id": operator_id,
        "role": "operations",
    }

    repository = Mock()

    repository.get_shipment.return_value = {
        "job": {
            "job_id": "EX999999",
            "customer": "Synthetic Customer",
        }
    }

    monkeypatch.setattr(
        "src.services.shipments.ShipmentRepository",
        lambda: repository,
    )

    monkeypatch.setattr(
        "src.services.ownership.verify_ownership",
        lambda chat_id, shipment: True,
    )

    result = {
        "status": "manual_review",
        "reason": "Responsibility unverified",
        "job_id": "EX999999",
        "question": "Verified customer D&D inquiry",
        "draft": None,
        "evidence": [
            {
                "citation": "Synthetic D&D record",
                "text": "Calculated amount: RM 2640.00",
                "source_type": "dd_investigation",
            }
        ],
    }

    return operator, result


def test_manual_evidence_persistence(environment):

    operator, result = environment

    ticket_id = create_processed_ticket(
        "999999999999",
        "synthetic-dd-001",
        result,
    )

    ticket = get_ticket(ticket_id, operator)

    assert ticket["status"] == "manual_review"
    assert ticket["job_id"] == "EX999999"
    assert ticket["draft"] is None

    evidence = json.loads(ticket["evidence_json"])

    assert len(evidence) == 1
    assert "2640.00" in evidence[0]["text"]


def test_duplicate_ticket_prevention(environment):

    operator, result = environment

    first = create_processed_ticket(
        "999999999999",
        "synthetic-dd-002",
        result,
    )

    second = create_processed_ticket(
        "999999999999",
        "synthetic-dd-002",
        result,
    )

    assert first == second

    with database.connection() as conn:

        count = conn.execute(
            "SELECT COUNT(*) FROM tickets"
        ).fetchone()[0]

    assert count == 1


def test_manual_ticket_approval_blocked(environment):

    operator, result = environment

    ticket_id = create_processed_ticket(
        "999999999999",
        "synthetic-dd-003",
        result,
    )

    with pytest.raises(PermissionError):

        approve_ticket(
            ticket_id,
            operator,
            "Synthetic customer response",
        )

    ticket = get_ticket(ticket_id, operator)

    assert ticket["status"] == "manual_review"
    assert ticket["draft"] is None


def test_ownership_recheck(environment, monkeypatch):

    operator, result = environment

    monkeypatch.setattr(
        "src.services.ownership.verify_ownership",
        lambda chat_id, shipment: False,
    )

    ticket_id = create_processed_ticket(
        "999999999999",
        "synthetic-dd-004",
        result,
    )

    ticket = get_ticket(ticket_id, operator)

    assert ticket["job_id"] is None
    assert ticket["draft"] is None
    assert json.loads(ticket["evidence_json"]) == []


def test_manual_investigation_audit(environment):

    operator, result = environment

    ticket_id = create_processed_ticket(
        "999999999999",
        "synthetic-dd-005",
        result,
    )

    with database.connection() as conn:

        row = conn.execute(
            """
            SELECT action FROM audit_logs
            WHERE ticket_id = ?
            """,
            (ticket_id,),
        ).fetchone()

    assert row["action"] == (
        "manual_investigation_created"
    )


def test_persisted_evidence_masking(environment):

    operator, result = environment

    result["evidence"][0]["text"] = (
        "Contact private@example.com"
    )

    ticket_id = create_processed_ticket(
        "999999999999",
        "synthetic-dd-006",
        result,
    )

    ticket = get_ticket(ticket_id, operator)

    assert "private@example.com" not in (
        ticket["evidence_json"]
    )
