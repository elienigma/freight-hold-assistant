import os
import time
import argparse

from src.database import connection, initialize
from src.services.email_service import EmailService


def get_review_limit():

    minutes = int(
        os.getenv("REVIEW_REMINDER_MINUTES", "120")
    )

    if minutes < 1:
        raise ValueError("Invalid review time limit")

    return minutes


def find_overdue_tickets():

    minutes = get_review_limit()

    with connection() as conn:

        rows = conn.execute(
            """
            SELECT id
            FROM tickets
            WHERE status = 'pending_review'
            AND reminder_sent_at IS NULL
            AND datetime(created_at) <
                datetime('now', ?)
            ORDER BY created_at
            """,
            (f"-{minutes} minutes",),
        ).fetchall()

    return [row["id"] for row in rows]


def send_reminder(ticket_id, email_service):

    minutes = get_review_limit()

    key = f"reminder_claim:{ticket_id}"

    with connection() as conn:

        conn.execute("BEGIN IMMEDIATE")

        ticket = conn.execute(
            """
            SELECT id, assigned_to
            FROM tickets
            WHERE id = ?
            AND status = 'pending_review'
            AND reminder_sent_at IS NULL
            AND datetime(created_at) <
                datetime('now', ?)
            """,
            (ticket_id, f"-{minutes} minutes"),
        ).fetchone()

        if not ticket:
            return "not_eligible"

        existing = conn.execute(
            """
            SELECT value FROM system_state
            WHERE key = ?
            """,
            (key,),
        ).fetchone()

        if existing:
            return "already_claimed"

        reviewer = conn.execute(
            """
            SELECT email FROM users
            WHERE id = ?
            AND active = 1
            AND role IN ('operations', 'supervisor')
            """,
            (ticket["assigned_to"],),
        ).fetchone()

        supervisors = conn.execute(
            """
            SELECT email FROM users
            WHERE role = 'supervisor'
            AND active = 1
            """
        ).fetchall()

        if not reviewer or not supervisors:
            return "missing_recipients"

        recipients = {
            reviewer["email"],
            *[row["email"] for row in supervisors],
        }

        conn.execute(
            """
            INSERT INTO system_state (key, value)
            VALUES (?, 'sending')
            """,
            (key,),
        )

        conn.execute(
            """
            INSERT INTO audit_logs
            (ticket_id, action)
            VALUES (?, 'reminder_started')
            """,
            (ticket_id,),
        )

    try:

        email_service.send_review_reminder(
            ticket_id,
            recipients,
        )

        with connection() as conn:

            conn.execute(
                """
                UPDATE tickets
                SET reminder_sent_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (ticket_id,),
            )

            conn.execute(
                """
                UPDATE system_state
                SET value = 'sent'
                WHERE key = ?
                """,
                (key,),
            )

            conn.execute(
                """
                INSERT INTO audit_logs
                (ticket_id, action)
                VALUES (?, 'reminder_sent')
                """,
                (ticket_id,),
            )

        return "sent"

    except Exception:

        with connection() as conn:

            conn.execute(
                """
                UPDATE system_state
                SET value = 'uncertain'
                WHERE key = ?
                """,
                (key,),
            )

            conn.execute(
                """
                INSERT INTO audit_logs
                (ticket_id, action)
                VALUES (?, 'reminder_outcome_uncertain')
                """,
                (ticket_id,),
            )

        return "manual_reconciliation_required"


def run_once():

    service = EmailService()

    tickets = find_overdue_tickets()

    print("Overdue tickets:", len(tickets))

    for ticket_id in tickets:

        result = send_reminder(
            ticket_id,
            service,
        )

        print(
            f"Ticket #{ticket_id}: {result}",
            flush=True,
        )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--once",
        action="store_true",
    )

    args = parser.parse_args()

    initialize()

    print("=" * 45)
    print("FREIGHT HOLD ASSISTANT")
    print("Email reminder worker")
    print("Review limit:", get_review_limit(), "minutes")
    print("=" * 45)

    if args.once:

        run_once()
        return

    try:

        while True:

            try:

                run_once()

            except Exception as error:

                print(
                    "Reminder check failed:",
                    type(error).__name__,
                )

            time.sleep(30)

    except KeyboardInterrupt:

        print("Reminder worker stopped.")


if __name__ == "__main__":

    main()
