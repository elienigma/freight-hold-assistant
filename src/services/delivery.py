import json
import argparse
import os

from src.services.demo_repository import DemoShipmentRepository

from src.database import connection, initialize
from src.services.telegram import TelegramClient
from src.services.shipments import ShipmentRepository
from src.services.ownership import normalize_customer
from src.privacy.gateway import PrivacyGateway

from src.services.real_demo_guard import (
    is_real_demo,
    validate_real_demo,
    allowed_chat,
    get_demo_repository,
    DEMO_JOB_ID,
)

from src.services.isolated_demo_repository import (
    IsolatedDemoRepository,
)


def deliver_ticket(ticket_id, client, repository):

    gateway = PrivacyGateway()

    real_demo = is_real_demo()

    if real_demo:

        validate_real_demo()

        if client.base_url != "https://api.telegram.org":
            return "invalid_real_api"

        if type(repository) is not IsolatedDemoRepository:
            return "unsafe_repository"

    elif client.base_url != "http://127.0.0.1:8082":
        return "blocked_non_simulator"

    with connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        ticket = conn.execute(
            """
            SELECT * FROM tickets
            WHERE id = ?
            """,
            (ticket_id,),
        ).fetchone()

        if not ticket:
            return "ticket_unavailable"

        if ticket["status"] != "approved":
            return "not_approved"

        if ticket["sent_at"]:
            return "already_sent"

        if not ticket["approved_by"]:
            return "approval_missing"

        if not ticket["approved_at"]:
            return "approval_missing"

        if not ticket["job_id"]:
            return "shipment_reference_missing"

        origin = (
            "telegram-real-demo"
            if real_demo
            else "telegram-simulator"
        )

        expected_prefix = (
            f"{origin}:{ticket['chat_id']}:"
        )

        if not str(
            ticket["external_message_id"] or ""
        ).startswith(expected_prefix):
            return "invalid_message_origin"

        if real_demo:

            if not allowed_chat(ticket["chat_id"]):
                return "unauthorized_demo_chat"

            if ticket["job_id"] != DEMO_JOB_ID:
                return "non_synthetic_shipment"

        reviewer = conn.execute(
            """
            SELECT id FROM users
            WHERE id = ?
            AND active = 1
            AND role IN ('operations', 'supervisor')
            """,
            (ticket["approved_by"],),
        ).fetchone()

        if not reviewer:
            return "invalid_approver"

        link = conn.execute(
            """
            SELECT customer_ref FROM chat_links
            WHERE chat_id = ?
            AND active = 1
            """,
            (ticket["chat_id"],),
        ).fetchone()

        shipment = repository.get_shipment(
            ticket["job_id"]
        )

        if not link or not shipment:
            return "ownership_failed"

        linked_customer = normalize_customer(
            link["customer_ref"]
        )

        shipment_customer = normalize_customer(
            shipment.get("job", {}).get("customer")
        )

        if (
            not linked_customer
            or linked_customer != shipment_customer
        ):
            return "ownership_failed"

        draft = str(ticket["draft"] or "").strip()

        if not draft or len(draft) > 4000:
            return "invalid_draft"

        if gateway.mask_text(draft) != draft:
            return "privacy_validation_failed"

        if real_demo:

            from src.agents.reply_agent import ReplyAgent
            from src.retrieval.demo_engine import DemoRetrievalEngine

            agent = ReplyAgent(repository=repository)
            agent.retrieval = DemoRetrievalEngine()

            expected = agent.process(
                ticket["chat_id"],
                "Why is shipment IM999999 on hold?",
            )

            if expected.get("status") != "pending_review":
                return "synthetic_validation_failed"

            expected_draft = str(expected.get("draft") or "")

            normalized_draft = draft.replace("\r\n", "\n").strip()

            normalized_expected = expected_draft.replace(
                "\r\n", "\n"
            ).strip()

            if normalized_draft != normalized_expected:
                return "non_synthetic_draft"

            draft = normalized_expected

        try:
            evidence = json.loads(
                ticket["evidence_json"]
            )
        except (ValueError, TypeError):
            return "invalid_evidence"

        if not isinstance(evidence, list) or not evidence:
            return "insufficient_evidence"

        if real_demo and evidence != expected.get("evidence"):
            return "non_synthetic_evidence"

        if not all(
            isinstance(item, dict)
            for item in evidence
        ):
            return "invalid_evidence"

        if not any(
            item.get("source_type") == "shipment_record"
            for item in evidence
        ):
            return "shipment_evidence_missing"

        if not any(
            item.get("source_type") == "current_procedure"
            for item in evidence
        ):
            return "procedure_evidence_missing"

        cursor = conn.execute(
            """
            UPDATE tickets
            SET status = 'sending',
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            AND status = 'approved'
            AND sent_at IS NULL
            """,
            (ticket_id,),
        )

        if cursor.rowcount != 1:
            return "delivery_already_claimed"

        conn.execute(
            """
            INSERT INTO audit_logs
            (ticket_id, action)
            VALUES (?, ?)
            """,
            (ticket_id, "delivery_started"),
        )

        chat_id = ticket["chat_id"]

    # The sending state is committed before contacting Telegram.
    # Never automatically retry an uncertain delivery.

    try:

        with connection() as conn:

            conn.execute("BEGIN IMMEDIATE")

            link = conn.execute(
                """
                SELECT customer_ref FROM chat_links
                WHERE chat_id = ?
                AND active = 1
                """,
                (chat_id,),
            ).fetchone()

            if (
                not link
                or normalize_customer(
                    link["customer_ref"]
                ) != shipment_customer
            ):

                conn.execute(
                    """
                    UPDATE tickets
                    SET status = 'send_failed',
                        updated_at = CURRENT_TIMESTAMP
                    WHERE id = ?
                    AND status = 'sending'
                    """,
                    (ticket_id,),
                )

                conn.execute(
                    """
                    INSERT INTO audit_logs
                    (ticket_id, action)
                    VALUES (?, ?)
                    """,
                    (
                        ticket_id,
                        "delivery_ownership_revoked",
                    ),
                )

                return "ownership_failed"

            response = client.send_message(
                chat_id,
                draft,
            )

            if not isinstance(response, dict):
                raise RuntimeError(
                    "Unconfirmed delivery"
                )

            if response.get("message_id") is None:
                raise RuntimeError(
                    "Unconfirmed delivery"
                )

            conn.execute(
                """
                UPDATE tickets
                SET status = 'sent',
                    sent_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                AND status = 'sending'
                """,
                (ticket_id,),
            )

            conn.execute(
                """
                INSERT INTO audit_logs
                (ticket_id, action)
                VALUES (?, ?)
                """,
                (ticket_id, "delivery_confirmed"),
            )

    except Exception:

        with connection() as conn:

            conn.execute(
                """
                UPDATE tickets
                SET status = 'send_failed',
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                AND status = 'sending'
                """,
                (ticket_id,),
            )

            conn.execute(
                """
                INSERT INTO audit_logs
                (ticket_id, action)
                VALUES (?, ?)
                """,
                (
                    ticket_id,
                    "delivery_outcome_uncertain",
                ),
            )

        return "delivery_requires_manual_review"

    return "sent"


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "ticket_id",
        type=int,
    )

    args = parser.parse_args()

    initialize()

    if is_real_demo():

        validate_real_demo()

        repository = get_demo_repository()

    else:

        repository = (
            DemoShipmentRepository()
            if os.getenv("DEMO_MODE") == "1"
            else ShipmentRepository()
        )

    result = deliver_ticket(
        args.ticket_id,
        TelegramClient(),
        repository,
    )

    print("Delivery result:", result)


if __name__ == "__main__":

    main()
    
