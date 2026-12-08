import os

from src.config import DATABASE_PATH, ROOT_DIR

from src.services.isolated_demo_repository import (
    IsolatedDemoRepository,
    DEMO_JOB_ID,
    DEMO_CUSTOMER,
)


REAL_API = "https://api.telegram.org"

SIMULATOR_API = "http://127.0.0.1:8082"


def is_real_demo():

    return os.getenv("TELEGRAM_MODE") == "real_demo"


def validate_real_demo():

    if not is_real_demo():
        raise RuntimeError("Real demo mode required")

    if os.getenv("DEMO_MODE") != "1":
        raise RuntimeError("Synthetic demo mode required")

    base_url = os.getenv(
        "TELEGRAM_API_BASE", ""
    ).rstrip("/")

    if base_url != REAL_API:
        raise RuntimeError("Invalid Telegram API")

    expected_database = (
        ROOT_DIR / "data" / "telegram_demo.db"
    ).resolve()

    if DATABASE_PATH.resolve() != expected_database:
        raise RuntimeError("Unsafe demo database")

    token = os.getenv("TELEGRAM_BOT_TOKEN", "")

    if not token or token in (
        "simulator-token",
        "YOUR_BOTFATHER_TOKEN",
    ):
        raise RuntimeError("Invalid bot configuration")

    chat_id = os.getenv(
        "DEMO_ALLOWED_CHAT_ID", ""
    ).strip()

    if not chat_id.isdecimal():
        raise RuntimeError("Authorized chat ID required")

    return True


def allowed_chat(chat_id):

    expected = os.getenv(
        "DEMO_ALLOWED_CHAT_ID", ""
    ).strip()

    return bool(
        expected
        and expected.isdecimal()
        and str(chat_id) == expected
    )


def get_demo_repository():

    validate_real_demo()

    return IsolatedDemoRepository()
