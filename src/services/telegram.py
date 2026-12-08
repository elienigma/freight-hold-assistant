import os

import httpx

from src.config import DATA_DIR


class TelegramClient:

    def __init__(self):

        self.base_url = os.getenv(
            "TELEGRAM_API_BASE",
            "http://127.0.0.1:8082",
        ).rstrip("/")

        self.token = os.getenv(
            "TELEGRAM_BOT_TOKEN"
        )

        if not self.token:
            raise RuntimeError(
                "Telegram bot token is missing"
            )

    def request(self, method, payload=None):

        url = (
            f"{self.base_url}"
            f"/bot{self.token}/{method}"
        )

        try:

            with httpx.Client(timeout=20) as client:

                response = client.post(
                    url,
                    json=payload or {},
                )

                response.raise_for_status()

                result = response.json()

        except (httpx.HTTPError, ValueError):

            raise RuntimeError(
                "Telegram request failed"
            ) from None

        if not isinstance(result, dict):
            raise RuntimeError(
                "Invalid Telegram response"
            )

        if not result.get("ok"):
            raise RuntimeError(
                "Telegram API rejected request"
            )

        return result.get("result")

    def get_me(self):

        return self.request("getMe")

    def get_updates(self, offset=None):

        payload = {
            "timeout": 0,
            "limit": 50,
            "allowed_updates": ["message"],
        }

        if offset is not None:
            payload["offset"] = offset

        return self.request(
            "getUpdates",
            payload,
        )

    def send_message(self, chat_id, text):

        text = str(text).strip()

        if not text or len(text) > 4000:
            raise ValueError(
                "Invalid message length"
            )

        return self.request(
            "sendMessage",
            {
                "chat_id": chat_id,
                "text": text,
            },
        )


if __name__ == "__main__":

    client = TelegramClient()

    bot = client.get_me()

    print("Telegram connection: SUCCESS")
    print("Bot username:", bot.get("username"))
    print("Bot ID:", bot.get("id"))
