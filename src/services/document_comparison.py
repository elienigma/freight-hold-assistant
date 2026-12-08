import re

from itertools import combinations
from decimal import Decimal, InvalidOperation

from src.services.discrepancies import normalize_company


def normalize_unit(value):

    value = str(value or "").strip().lower()

    aliases = {
        "carton": "cartons",
        "cartons": "cartons",
        "ctn": "cartons",
        "ctns": "cartons",
        "piece": "pieces",
        "pieces": "pieces",
        "pcs": "pieces",
        "package": "packages",
        "packages": "packages",
    }

    return aliases.get(value)


def normalize_description(value):

    return re.sub(
        r"\s+",
        " ",
        str(value or "").strip().lower(),
    )


def compare_shipment_documents(documents):

    discrepancies = []
    observations = []
    comparisons = []
    missing = []

    supported_types = {
        "bill_of_lading",
        "invoice",
        "packing_list",
        "declaration_k1",
        "declaration_k2",
    }

    documents = [
        document for document in documents
        if document.get("document_type")
        in supported_types
    ]

    for first, second in combinations(documents, 2):

        type_a = first["document_type"]
        type_b = second["document_type"]

        if type_a == type_b:
            continue

        reference = {
            "source_a": first["source"],
            "page_a": first.get("page", 1),
            "source_b": second["source"],
            "page_b": second.get("page", 1),
            "type_a": type_a,
            "type_b": type_b,
            "policy": "SOP-IMP-07 v3, page 1",
            "review_required": True,
        }

        for field in (
            "consignee",
            "weight_kg",
            "quantity",
            "description",
        ):

            a = first.get(field)
            b = second.get(field)

            if a in (None, "") or b in (None, ""):
                continue

            difference = None

            if field == "consignee":

                mismatch = (
                    normalize_company(a)
                    != normalize_company(b)
                )

            elif field == "weight_kg":

                try:

                    a = Decimal(str(a))
                    b = Decimal(str(b))

                    if (
                        not a.is_finite()
                        or not b.is_finite()
                        or a <= 0
                        or b <= 0
                    ):
                        raise ValueError("Invalid weight")

                    difference = (
                        abs(a - b) / max(a, b) * 100
                    )

                    mismatch = difference > Decimal("1")

                except (InvalidOperation, ValueError):

                    missing.append("Invalid weight value")
                    continue

            elif field == "quantity":

                unit_a = normalize_unit(
                    first.get("quantity_unit")
                )

                unit_b = normalize_unit(
                    second.get("quantity_unit")
                )

                if not unit_a or unit_a != unit_b:

                    observations.append({
                        **reference,
                        "field": field,
                        "reason": (
                            "Quantity units are not "
                            "confirmed equivalent"
                        ),
                    })

                    continue

                try:

                    a = Decimal(str(a))
                    b = Decimal(str(b))

                    if (
                        not a.is_finite()
                        or not b.is_finite()
                        or a < 0
                        or b < 0
                    ):
                        raise ValueError("Invalid quantity")

                    mismatch = a != b

                except (InvalidOperation, ValueError):

                    missing.append("Invalid quantity value")
                    continue

            else:

                if (
                    normalize_description(a)
                    != normalize_description(b)
                ):

                    observations.append({
                        **reference,
                        "field": "description",
                        "reason": (
                            "Different goods descriptions "
                            "require semantic and human review"
                        ),
                    })

                continue

            comparisons.append({
                **reference,
                "field": field,
                "mismatch": mismatch,
            })

            if mismatch:

                discrepancies.append({
                    **reference,
                    "field": field,
                    "difference_percent": (
                        str(round(difference, 4))
                        if difference is not None
                        else None
                    ),
                    "verified": False,
                })

        # Buyer and importer are not automatically
        # equivalent to the consignee.

        for left, right in (
            (first, second),
            (second, first),
        ):

            consignee = left.get("consignee")

            for party_field in ("buyer", "importer"):

                party = right.get(party_field)

                if consignee and party:

                    if (
                        normalize_company(consignee)
                        != normalize_company(party)
                    ):

                        observations.append({
                            **reference,
                            "field": party_field,
                            "reason": (
                                "Party names differ; "
                                "commercial relationship "
                                "requires verification"
                            ),
                        })

    for field in (
        "consignee",
        "weight_kg",
        "quantity",
    ):

        if not any(
            item["field"] == field
            for item in comparisons
        ):

            missing.append(
                f"No comparable {field} records"
            )

    return {
        "status": (
            "candidate_discrepancies_found"
            if discrepancies
            else "manual_review"
            if observations or missing
            else "no_discrepancies_detected"
        ),
        "documents_compared": len(documents),
        "comparison_count": len(comparisons),
        "comparisons": comparisons,
        "discrepancies": discrepancies,
        "observations": observations,
        "missing_evidence": sorted(set(missing)),
        "manual_review_required": True,
        "customer_reply_allowed": False,
    }
