import re
import json

from collections import Counter

from src.retrieval.case_extraction import (
    extract_cases,
    APPROVAL_FILE,
)

from src.privacy.gateway import PrivacyGateway


CONTACT_PATTERN = re.compile(
    r"\b(contact|telephone|mobile|whatsapp|"
    r"email address|phone number)\b"
    r"|\[(PHONE|EMAIL|NRIC|PASSPORT)\]",
    re.I,
)

UNRELIABLE_PATTERN = re.compile(
    r"\b(TBC|without approval|by mistake|"
    r"not recorded|not updated)\b",
    re.I,
)


def exclusion_reason(passage):

    text = passage["text"]

    if CONTACT_PATTERN.search(text):

        return "contact_information"

    if passage["section"] == 5:

        return "unverified_historical_outcome"

    if UNRELIABLE_PATTERN.search(text):

        return "unreliable_historical_action"

    if not PrivacyGateway().validate(text):

        return "privacy_validation_failed"

    return None


def load_safe_passages():

    if not APPROVAL_FILE.exists():

        raise RuntimeError(
            "Historical content review required"
        )

    approved = set(json.loads(
        APPROVAL_FILE.read_text(
            encoding="utf-8"
        )
    ))

    safe = []
    excluded = Counter()

    for passage in extract_cases():

        if passage["fingerprint"] not in approved:

            excluded["not_approved"] += 1

            continue

        reason = exclusion_reason(passage)

        if reason:

            excluded[reason] += 1

            continue

        safe.append(passage)

    return safe, excluded


if __name__ == "__main__":

    safe, excluded = load_safe_passages()

    print("=" * 45)
    print("HISTORICAL PRIVACY HARDENING")
    print("=" * 45)

    print("Eligible passages:", len(safe))

    print(
        "Excluded passages:",
        sum(excluded.values()),
    )

    print(
        "Exclusion reasons:",
        dict(excluded),
    )

    print(
        "Cases represented:",
        len({
            item["case_id"]
            for item in safe
        }),
    )

    print("Historical outcomes indexed: NO")
    print("Contact passages indexed: NO")
    print("External AI requests: NO")
