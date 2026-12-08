import re
import json
import hashlib

from collections import Counter

import pymupdf

from src.config import DATA_DIR
from src.privacy.gateway import PrivacyGateway
from src.retrieval.case_registry import CaseRegistry


APPROVAL_FILE = DATA_DIR / "approved_case_passages.json"

ALLOWED_SECTIONS = {
    2: "What happened",
    3: "Cause found",
    4: "Action taken",
    5: "Outcome",
}

HEADING = re.compile(
    r"^([1-6])\.\s+(.+)$"
)

FOOTER = re.compile(
    r"^(Selat Bestari Logistics\s*\|"
    r"|Fictional document"
    r"|Page \d+ of \d+)",
    re.I,
)

IDENTIFIERS = (
    re.compile(r"\b(?:IM|EX)\d{6,10}\b", re.I),
    re.compile(r"\b[A-Z]{4}\s?\d{7}\b", re.I),
    re.compile(
        r"\b(?:B/L|BL|invoice|permit)\s*"
        r"(?:no\.?|number|ref\.?)\s*"
        r"[:#]?\s*[A-Z0-9/-]+",
        re.I,
    ),
)

RESTRICTED = re.compile(
    r"\b(passport|pasport|nric|mykad|"
    r"bank account|home address|signature)\b",
    re.I,
)


def sanitize_passage(text):

    text = " ".join(text.split())

    if RESTRICTED.search(text):
        return None

    for pattern in IDENTIFIERS:

        text = pattern.sub(
            "[REFERENCE]",
            text,
        )

    gateway = PrivacyGateway()

    return gateway.prepare_for_ai(text)


def extract_sections(text):

    sections = {}

    active = None

    for line in text.splitlines():

        line = line.strip()

        if not line:
            continue

        if FOOTER.match(line):
            active = None
            continue

        heading = HEADING.match(line)

        if heading:

            number = int(heading.group(1))

            active = None

            if (
                number in ALLOWED_SECTIONS
                and heading.group(2).strip().lower()
                == ALLOWED_SECTIONS[number].lower()
            ):

                active = number

                sections.setdefault(number, [])

            continue

        if active is not None:

            sections[active].append(line)

    results = []

    for number, lines in sections.items():

        text = sanitize_passage(
            " ".join(lines)
        )

        if text and len(text) >= 15:

            results.append({
                "section": number,
                "heading": ALLOWED_SECTIONS[number],
                "text": text,
            })

    return results


def extract_cases(registry=None):

    registry = registry or CaseRegistry()

    passages = []

    for record in registry.list_cases():

        path = registry.directory / record["file"]

        with pymupdf.open(path) as document:

            for number, page in enumerate(
                document, start=1
            ):

                for section in extract_sections(
                    page.get_text()
                ):

                    passage = {
                        "case_id": record["case_id"],
                        "page": number,
                        "section": section["section"],
                        "heading": section["heading"],
                        "text": section["text"],
                        "source_type": "historical_case",
                        "authoritative_policy": False,
                        "current_shipment_evidence": False,
                        "citation": (
                            f"{record['case_id']}, "
                            f"page {number}, "
                            f"section {section['section']}"
                        ),
                    }

                    payload = json.dumps(
                        passage,
                        sort_keys=True,
                        ensure_ascii=False,
                    )

                    passage["fingerprint"] = (
                        hashlib.sha256(
                            payload.encode("utf-8")
                        ).hexdigest()
                    )

                    passages.append(passage)

    return passages


if __name__ == "__main__":

    passages = extract_cases()

    print("=" * 45)
    print("HISTORICAL CASE EXTRACTION")
    print("=" * 45)

    print("Candidate passages:", len(passages))

    print(
        "Cases represented:",
        len({
            item["case_id"]
            for item in passages
        }),
    )

    print(
        "Sections:",
        dict(Counter(
            item["heading"]
            for item in passages
        )),
    )

    print("Raw PDF text persisted: NO")
    print("External AI requests: NO")
    print("Human content review required: YES")
