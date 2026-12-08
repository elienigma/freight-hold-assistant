import time
import os

from src.services.demo_repository import DemoShipmentRepository

from src.database import initialize, connection

from src.services.telegram import TelegramClient

from src.services.tickets import (
    create_processed_ticket,
)

from src.agents.reply_agent import ReplyAgent


from src.services.real_demo_guard import (
    is_real_demo,
    validate_real_demo,
    allowed_chat,
    get_demo_repository,
)

OFFSET_KEY = (
    "telegram_real_demo_offset"
    if is_real_demo()
    else "telegram_simulator_offset"
)

agent = None


def get_agent():

    global agent

    if agent is None:

        if is_real_demo():

            validate_real_demo()

            from src.retrieval.demo_engine import DemoRetrievalEngine

            agent = ReplyAgent(
                repository=get_demo_repository()
            )

            agent.retrieval = DemoRetrievalEngine()

            print("REAL DEMO: Synthetic records only")

            return agent

        agent = ReplyAgent()

        if os.getenv("DEMO_MODE") == "1":

            if TelegramClient().base_url != "http://127.0.0.1:8082":
                raise RuntimeError("Demo mode requires local simulator")

            agent.repository = DemoShipmentRepository()

            print("DEMO MODE: Synthetic shipment enabled")

    return agent


def get_offset():

    with connection() as conn:

        row = conn.execute(
            """
            SELECT value
            FROM system_state
            WHERE key = ?
            """,
            (OFFSET_KEY,),
        ).fetchone()

    return int(row["value"]) if row else None


def save_offset(offset):

    with connection() as conn:

        conn.execute(
            """
            INSERT INTO system_state (key, value)
            VALUES (?, ?)
            ON CONFLICT(key)
            DO UPDATE SET value = excluded.value
            """,
            (OFFSET_KEY, str(offset)),
        )


def process_update(update):

    message = update.get("message")

    if not isinstance(message, dict):

        return None

    chat = message.get("chat", {})

    chat_id = chat.get("id")
    message_id = message.get("message_id")

    if chat_id is None or message_id is None:

        return None

    if chat.get("type") != "private":

        return None

    if is_real_demo():

        validate_real_demo()

        if not allowed_chat(chat_id):
            return None

        if str(message.get("from", {}).get("id")) != str(chat_id):
            return None

        if message.get("text") != (
            "Why is shipment IM999999 on hold?"
        ):
            return None

    origin = (
        "telegram-real-demo"
        if is_real_demo()
        else "telegram-simulator"
    )

    external_id = (
        f"{origin}:{chat_id}:{message_id}"
    )

    with connection() as conn:

        existing = conn.execute(
            """
            SELECT id FROM tickets
            WHERE external_message_id = ?
            """,
            (external_id,),
        ).fetchone()

        if existing:

            return existing["id"]

    text = message.get("text", "")

    result = get_agent().process(
        str(chat_id),
        text,
    )

    ticket_id = create_processed_ticket(
        chat_id=str(chat_id),
        external_message_id=external_id,
        result=result,
    )

    print(
        f"Ticket #{ticket_id}: "
        f"{result['status']}",
        flush=True,
    )

    return ticket_id


def poll_once(client):

    offset = get_offset()

    updates = client.get_updates(offset)

    if not isinstance(updates, list):

        raise RuntimeError(
            "Invalid updates response"
        )

    processed = 0

    for update in sorted(
        updates,
        key=lambda item: item["update_id"],
    ):

        update_id = update["update_id"]

        ticket_id = process_update(update)

        save_offset(update_id + 1)

        if ticket_id is not None:

            processed += 1

    return processed


def main():

    if is_real_demo():
        validate_real_demo()

    initialize()

    client = TelegramClient()

    if not is_real_demo() and (
        client.base_url != "http://127.0.0.1:8082"
    ):
        raise RuntimeError("Unsafe Telegram configuration")

    client.get_me()

    get_agent()

    print("=" * 50)
    print("FREIGHT HOLD ASSISTANT")
    print(
        "Real Telegram demo worker started"
        if is_real_demo()
        else "Telegram simulator worker started"
    )
    print("Mode: evidence-grounded draft generation")
    print("Customer ownership: REQUIRED")
    print("Human approval: REQUIRED")
    print("Automatic replies: DISABLED")
    print("=" * 50)

    try:

        while True:

            try:

                poll_once(client)

                time.sleep(3)

            except Exception as error:

                print(
                    "Processing failed: "
                    f"{type(error).__name__}. "
                    "Retrying in 10 seconds.",
                    flush=True,
                )

                time.sleep(10)

    except KeyboardInterrupt:

        print("\nTelegram worker stopped.")


if __name__ == "__main__":

    main()
