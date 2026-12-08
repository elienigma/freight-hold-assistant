import os
import smtplib

from email.message import EmailMessage
from src.config import DATA_DIR


class EmailService:

    def __init__(self):

        self.host = os.getenv(
            "SMTP_HOST",
            "127.0.0.1",
        )

        self.port = int(
            os.getenv("SMTP_PORT", "1026")
        )

        self.sender = (
            "freight-assistant@example.test"
        )

        # Local simulator only.
        if self.host != "127.0.0.1":
            raise RuntimeError(
                "External SMTP is disabled"
            )

    def send_review_reminder(
        self,
        ticket_id,
        recipients,
    ):

        ticket_id = int(ticket_id)

        recipients = sorted({
            str(address).strip()
            for address in recipients
            if address
        })

        if not recipients:
            raise ValueError(
                "No reminder recipients"
            )

        message = EmailMessage()

        message["From"] = self.sender

        message["To"] = ", ".join(
            recipients
        )

        message["Subject"] = (
            f"Review overdue - Ticket #{ticket_id}"
        )

        message.set_content(
            "Freight Hold Assistant\n\n"
            f"Ticket #{ticket_id} requires "
            "your attention.\n\n"
            "The ticket has exceeded the "
            "configured review time limit.\n\n"
            "Please sign in to the application "
            "to review the ticket:\n"
            f"http://127.0.0.1:8000/tickets/{ticket_id}"
            "\n\n"
            "This notification contains no "
            "customer or shipment details.\n"
        )

        with smtplib.SMTP(
            self.host,
            self.port,
            timeout=10,
        ) as smtp:

            refused = smtp.send_message(message)

            if refused:
                raise RuntimeError(
                    "One or more recipients refused"
                )

        return True
