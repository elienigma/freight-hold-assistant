import re
import unicodedata


class PrivacyGateway:
    """Initial local personal-data masking layer."""

    PATTERNS = {
        "EMAIL": re.compile(
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"
        ),
        "NRIC": re.compile(
            r"(?<!\d)\d{6}[- ]?\d{2}[- ]?\d{4}(?!\d)"
        ),
        "PHONE": re.compile(
            r"(?<!\w)(?:\+?60[- ]?|0)"
            r"1\d[- ]?\d{3,4}[- ]?\d{4}(?!\d)"
        ),
        "PASSPORT": re.compile(
            r"\b(?:passport|pasport)\s*(?:no\.?|number)?"
            r"\s*[:#]?\s*[A-Z0-9]{6,12}\b",
            re.IGNORECASE,
        ),
    }

    SENSITIVE_FIELDS = {
        "name", "full_name", "contact_name", "person_name",
        "email", "email_address", "phone", "mobile",
        "telephone", "address", "home_address", "nric",
        "ic_number", "passport", "passport_number",
        "telegram_chat_id", "chat_id", "signature",
        "bank_account", "contact_person",
    }

    def __init__(self, known_entities=None):
        self.known_entities = sorted(
            {
                str(value).strip()
                for value in (known_entities or [])
                if value and len(str(value).strip()) >= 3
            },
            key=len,
            reverse=True,
        )

    def mask_text(self, text):
        if not isinstance(text, str):
            raise TypeError("Only extracted text is accepted")

        result = unicodedata.normalize("NFKC", text)

        for entity in self.known_entities:
            result = re.sub(
                re.escape(entity),
                "[PRIVATE_ENTITY]",
                result,
                flags=re.IGNORECASE,
            )

        for label, pattern in self.PATTERNS.items():
            result = pattern.sub(f"[{label}]", result)

        return result

    def mask_record(self, record):
        result = {}

        for key, value in record.items():
            field = str(key).strip().lower()
            field = re.sub(r"[\s-]+", "_", field)

            if field in self.SENSITIVE_FIELDS:
                result[key] = "[REDACTED]"
            elif isinstance(value, dict):
                result[key] = self.mask_record(value)
            elif isinstance(value, list):
                result[key] = [
                    self.mask_record(item)
                    if isinstance(item, dict)
                    else self.mask_text(str(item))
                    for item in value
                ]
            elif isinstance(value, str):
                result[key] = self.mask_text(value)
            else:
                result[key] = value

        return result

    def validate(self, text):
        if not isinstance(text, str):
            return False

        for pattern in self.PATTERNS.values():
            if pattern.search(text):
                return False

        for entity in self.known_entities:
            if entity.casefold() in text.casefold():
                return False

        return True

    def prepare_for_ai(self, text):
        masked = self.mask_text(text)

        if not self.validate(masked):
            raise ValueError("Privacy validation failed")

        return masked
