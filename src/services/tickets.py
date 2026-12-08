import json

from src.database import connection


def create_manual_ticket(
    chat_id,
    external_message_id,
    reason="Manual review required",
):

    with connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute(
            """
            SELECT id FROM tickets
            WHERE external_message_id = ?
            """,
            (external_message_id,),
        ).fetchone()

        if existing:
            return existing["id"]

        reviewer = conn.execute(
            """
            SELECT id FROM users
            WHERE role = 'operations'
            AND active = 1
            ORDER BY id
            LIMIT 1
            """
        ).fetchone()

        cursor = conn.execute(
            """
            INSERT INTO tickets (
                external_message_id,
                chat_id,
                question,
                draft,
                evidence_json,
                status,
                assigned_to
            )
            VALUES (?, ?, ?, NULL, ?, ?, ?)
            """,
            (
                external_message_id,
                str(chat_id),
                "Customer inquiry requires review",
                json.dumps([]),
                "manual_review",
                reviewer["id"] if reviewer else None,
            ),
        )

        ticket_id = cursor.lastrowid

        conn.execute(
            """
            INSERT INTO audit_logs
            (ticket_id, action)
            VALUES (?, ?)
            """,
            (ticket_id, "manual_ticket_created"),
        )

        return ticket_id


def get_ticket(ticket_id, user):

    if not user:
        return None

    with connection() as conn:

        if user["role"] == "supervisor":

            row = conn.execute(
                "SELECT * FROM tickets WHERE id = ?",
                (ticket_id,),
            ).fetchone()

        elif user["role"] == "operations":

            row = conn.execute(
                """
                SELECT * FROM tickets
                WHERE id = ? AND assigned_to = ?
                """,
                (ticket_id, user["id"]),
            ).fetchone()

        else:

            return None

        return dict(row) if row else None


def reject_ticket(ticket_id, user):

    if not user or user["role"] not in (
        "operations", "supervisor"
    ):

        raise PermissionError("Access denied")

    with connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        query = """
            UPDATE tickets
            SET status = 'rejected',
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            AND status IN (
                'pending_review', 'manual_review'
            )
        """

        params = [ticket_id]

        if user["role"] == "operations":

            query += " AND assigned_to = ?"
            params.append(user["id"])

        cursor = conn.execute(query, params)

        if cursor.rowcount != 1:

            raise PermissionError(
                "Ticket unavailable or invalid state"
            )

        conn.execute(
            """
            INSERT INTO audit_logs
            (user_id, ticket_id, action)
            VALUES (?, ?, ?)
            """,
            (
                user["id"],
                ticket_id,
                "ticket_rejected",
            ),
        )
def approve_ticket(ticket_id, user, draft):

    if not user or user["role"] not in (
        "operations", "supervisor"
    ):
        raise PermissionError("Access denied")

    draft = str(draft).strip()

    if not draft or len(draft) > 4000:
        raise ValueError("Invalid draft")

    with connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        query = """
            UPDATE tickets
            SET draft = ?,
                status = 'approved',
                approved_by = ?,
                approved_at = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            AND status = 'pending_review'
            AND draft IS NOT NULL
            AND evidence_json NOT IN ('[]', '{}', '')
        """

        params = [
            draft,
            user["id"],
            ticket_id,
        ]

        if user["role"] == "operations":

            query += " AND assigned_to = ?"
            params.append(user["id"])

        cursor = conn.execute(query, params)

        if cursor.rowcount != 1:

            raise PermissionError(
                "Ticket unavailable or insufficient evidence"
            )

        conn.execute(
            """
            INSERT INTO audit_logs
            (user_id, ticket_id, action)
            VALUES (?, ?, ?)
            """,
            (
                user["id"],
                ticket_id,
                "ticket_approved",
            ),
        )
def create_processed_ticket(
    chat_id,
    external_message_id,
    result,
):

    from src.services.ownership import verify_ownership
    from src.services.shipments import ShipmentRepository
    from src.privacy.gateway import PrivacyGateway

    status = result.get("status")
    draft = result.get("draft")
    evidence = result.get("evidence", [])
    job_id = result.get("job_id")

    from src.services.real_demo_guard import (
        is_real_demo,
        validate_real_demo,
        allowed_chat,
        get_demo_repository,
        DEMO_JOB_ID,
    )

    if is_real_demo():

        validate_real_demo()

        if not allowed_chat(chat_id):
            raise PermissionError("Unauthorized demo account")

        expected_prefix = f"telegram-real-demo:{chat_id}:"

        if not str(external_message_id).startswith(expected_prefix):
            raise PermissionError("Invalid demo message origin")

        if status != "pending_review" or job_id != DEMO_JOB_ID:
            return create_manual_ticket(
                chat_id,
                external_message_id,
            )

        shipment = get_demo_repository().get_shipment(job_id)

        if not verify_ownership(str(chat_id), shipment):
            return create_manual_ticket(
                chat_id,
                external_message_id,
            )

    if status == "manual_review":

        draft = None

        if not job_id or not evidence:

            return create_manual_ticket(
                chat_id,
                external_message_id,
            )

        # Recheck ownership before persisting
        # shipment-specific manual evidence.

        try:

            repository = ShipmentRepository()

            shipment = repository.get_shipment(
                job_id
            )

            if not shipment or not verify_ownership(
                str(chat_id), shipment
            ):

                return create_manual_ticket(
                    chat_id,
                    external_message_id,
                )

        except Exception:

            return create_manual_ticket(
                chat_id,
                external_message_id,
            )

    elif status == "pending_review":

        if not draft or not evidence or not job_id:

            return create_manual_ticket(
                chat_id,
                external_message_id,
            )

    else:

        return create_manual_ticket(
            chat_id,
            external_message_id,
        )

    gateway = PrivacyGateway()

    safe_evidence = [
        {
            "citation": gateway.mask_text(
                str(item.get("citation", ""))
            ),
            "text": gateway.mask_text(
                str(item.get("text", ""))
            ),
            "source_type": gateway.mask_text(
                str(item.get("source_type", ""))
            ),
        }
        for item in evidence
    ]

    if draft and gateway.mask_text(draft) != draft:

        return create_manual_ticket(
            chat_id,
            external_message_id,
        )

    with connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        existing = conn.execute(
            """
            SELECT id FROM tickets
            WHERE external_message_id = ?
            """,
            (external_message_id,),
        ).fetchone()

        if existing:

            return existing["id"]

        reviewer = conn.execute(
            """
            SELECT id FROM users
            WHERE role = 'operations'
            AND active = 1
            ORDER BY id
            LIMIT 1
            """
        ).fetchone()

        cursor = conn.execute(
            """
            INSERT INTO tickets (
                external_message_id,
                chat_id,
                job_id,
                question,
                draft,
                evidence_json,
                status,
                assigned_to
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                external_message_id,
                str(chat_id),
                job_id,
                gateway.mask_text(
                    result.get(
                        "question",
                        "Customer inquiry requires review",
                    )
                ),
                draft,
                json.dumps(safe_evidence),
                status,
                reviewer["id"] if reviewer else None,
            ),
        )

        ticket_id = cursor.lastrowid

        action = (
            "manual_investigation_created"
            if status == "manual_review"
            else "evidence_draft_created"
        )

        conn.execute(
            """
            INSERT INTO audit_logs (
                ticket_id, action
            )
            VALUES (?, ?)
            """,
            (ticket_id, action),
        )

        return ticket_id
