import json

from src.database import connection


def main():

    evidence = [
        {
            "citation": "Synthetic demonstration record",
            "text": (
                "The fictional shipment is awaiting "
                "import permit approval."
            ),
        },
        {
            "citation": "SOP-IMP-04 v3",
            "text": (
                "Permit-related delays require "
                "confirmation of approval status."
            ),
        },
    ]

    with connection() as conn:

        reviewer = conn.execute(
            """
            SELECT id FROM users
            WHERE username = 'operator'
            AND active = 1
            """
        ).fetchone()

        if not reviewer:
            raise RuntimeError("Operator unavailable")

        conn.execute(
            """
            INSERT OR IGNORE INTO tickets (
                external_message_id,
                chat_id,
                question,
                draft,
                evidence_json,
                status,
                assigned_to
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                "demo-draft-001",
                "synthetic-demo-chat",
                "Why is my fictional shipment on hold?",
                (
                    "Your demonstration shipment is "
                    "currently awaiting import permit "
                    "approval. Our operations team "
                    "will monitor the approval status "
                    "and provide further updates."
                ),
                json.dumps(evidence),
                "pending_review",
                reviewer["id"],
            ),
        )

        ticket = conn.execute(
            """
            SELECT id, status FROM tickets
            WHERE external_message_id = ?
            """,
            ("demo-draft-001",),
        ).fetchone()

        print("Demo ticket ID:", ticket["id"])
        print("Status:", ticket["status"])
        print("Synthetic data only: YES")


if __name__ == "__main__":
    main()
