import json

import pymupdf

from src.config import DATA_DIR
from src.retrieval.registry import ProcedureRegistry
from src.privacy.gateway import PrivacyGateway


def get_approved_page(doc_code, version, page_number):

    registry = ProcedureRegistry()

    record = registry.get_current(doc_code)

    if not record:
        return None

    if record["version"] != version:
        return None

    if page_number < 1:
        return None

    review_file = (
        DATA_DIR / "approved_procedure_pages.json"
    )

    if not review_file.is_file():
        return None

    approvals = json.loads(
        review_file.read_text(encoding="utf-8")
    )

    filename = record["file"]

    if page_number not in approvals.get(filename, []):
        return None

    path = (
        registry.directory / filename
    ).resolve()

    if not path.is_relative_to(
        registry.directory.resolve()
    ):
        return None

    if path.suffix.lower() != ".pdf":
        return None

    with pymupdf.open(path) as document:

        if page_number > len(document):
            return None

        raw_text = document[
            page_number - 1
        ].get_text().strip()

    if len(raw_text) < 40:
        return None

    gateway = PrivacyGateway()

    safe_text = gateway.mask_text(raw_text)

    gateway.prepare_for_ai(safe_text)

    return {
        "doc_code": record["doc_code"],
        "version": record["version"],
        "title": gateway.mask_text(record["title"]),
        "page": page_number,
        "text": safe_text,
    }
