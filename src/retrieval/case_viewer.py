import re

from src.retrieval.case_safety import (
    load_safe_passages,
)

from src.privacy.gateway import PrivacyGateway


def get_approved_case_passage(
    case_id,
    page_number,
    section_number,
):

    if not re.fullmatch(
        r"CC-\d{4}-\d{3}",
        case_id,
    ):

        return None

    if page_number < 1:

        return None

    if section_number not in (2, 3, 4):

        return None

    passages, _ = load_safe_passages()

    for item in passages:

        if (
            item["case_id"] == case_id
            and item["page"] == page_number
            and item["section"] == section_number
        ):

            gateway = PrivacyGateway()

            return {
                "case_id": case_id,
                "page": page_number,
                "section": section_number,
                "heading": item["heading"],
                "text": gateway.prepare_for_ai(
                    item["text"]
                ),
                "source_type": "historical_case",
                "authoritative_policy": False,
                "current_shipment_evidence": False,
            }

    return None
