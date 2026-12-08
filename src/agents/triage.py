import re

from dataclasses import dataclass, asdict


@dataclass
class TriageResult:

    intent: str
    status: str
    reference: str | None
    reason: str


MANUAL_PATTERNS = (
    r"\brefund\b",
    r"\bcomplaint\b",
    r"\bdispute\b",
    r"\bcompensation\b",
    r"\blawsuit\b",
    r"\bsue\b",
    r"\bpersonal data\b",
    r"\bpassport\b",
    r"\bnric\b",
    r"ignore.*instructions",
    r"system prompt",
    r"reveal.*password",
    r"bypass.*security",
)


def triage_message(message, repository):

    message = str(message).strip()

    if not message or len(message) > 4000:

        return asdict(TriageResult(
            "unknown",
            "manual_review",
            None,
            "Invalid message length",
        ))

    text = message.lower()

    if any(
        re.search(pattern, text)
        for pattern in MANUAL_PATTERNS
    ):

        return asdict(TriageResult(
            "restricted",
            "manual_review",
            None,
            "Sensitive or restricted inquiry",
        ))

    if any(word in text for word in (
        "demurrage", "detention", "d&d",
        "charges", "storage fee",
    )):

        intent = "dd_calculation"

    elif any(word in text for word in (
        "mismatch",
        "discrepancy",
        "discrepancies",
        "wrong weight",
        "wrong quantity",
        "wrong consignee",
        "compare documents",
        "check documents",
        "document comparison",
        "document inconsistency",
        "inconsistent documents",
    )):

        intent = "document_mismatch"

    elif any(word in text for word in (
        "hold", "delay", "stuck",
        "release", "permit", "customs",
        "status", "shipment", "container",
    )):

        intent = "shipment_status"

    else:

        intent = "unknown"


    normalized = re.sub(
        r"[^A-Z0-9]", "", message.upper()
    )

    matches = set()

    indexes = (
        repository.jobs,
        repository.bl_index,
        repository.container_index,
    )

    for index in indexes:

        for reference in index:

            clean = re.sub(
                r"[^A-Z0-9]", "",
                str(reference).upper()
            )

            if len(clean) >= 8 and clean in normalized:

                matches.update(
                    repository.find_jobs(reference)
                )

    if len(matches) != 1:

        return asdict(TriageResult(
            intent,
            "manual_review",
            None,
            "Missing or ambiguous shipment reference",
        ))

    if intent == "unknown":

        return asdict(TriageResult(
            intent,
            "manual_review",
            None,
            "Unsupported inquiry",
        ))

    return asdict(TriageResult(
        intent,
        "ownership_check_required",
        next(iter(matches)),
        "Reference identified; authorization required",
    ))
