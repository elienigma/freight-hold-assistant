import re

from decimal import Decimal


def normalize_company(value):

    return re.sub(
        r"[^A-Z0-9]",
        "",
        str(value).upper(),
    )


def compare_documents(documents):

    discrepancies = []
    missing = []

    fields = (
        "consignee",
        "weight_kg",
        "quantity",
    )

    for field in fields:

        available = [
            document
            for document in documents
            if document.get(field) not in (None, "")
        ]

        if len(available) < 2:

            missing.append(field)
            continue

        baseline = available[0]

        for document in available[1:]:

            first = baseline[field]
            second = document[field]

            difference = None

            if field == "consignee":

                mismatch = (
                    normalize_company(first)
                    != normalize_company(second)
                )

            elif field == "weight_kg":

                a = Decimal(str(first))
                b = Decimal(str(second))

                denominator = max(abs(a), abs(b))

                difference = (
                    abs(a - b) / denominator * 100
                    if denominator else Decimal("0")
                )

                mismatch = difference > Decimal("1")

            else:

                mismatch = (
                    Decimal(str(first))
                    != Decimal(str(second))
                )

            if mismatch:

                discrepancies.append({
                    "field": field,
                    "source_a": baseline["source"],
                    "source_b": document["source"],
                    "difference_percent": (
                        str(round(difference, 4))
                        if difference is not None
                        else None
                    ),
                    "policy": "SOP-IMP-07 v3, page 1",
                    "review_required": True,
                })

    return {
        "status": (
            "discrepancies_found"
            if discrepancies
            else "insufficient_evidence"
            if missing
            else "no_discrepancies_detected"
        ),
        "discrepancies": discrepancies,
        "missing_fields": missing,
        "manual_review_required": True,
    }


if __name__ == "__main__":

    # Synthetic data only.

    documents = [
        {
            "source": "Synthetic BL",
            "consignee": "Example Sdn. Bhd.",
            "weight_kg": 10000,
            "quantity": 100,
        },
        {
            "source": "Synthetic Invoice",
            "consignee": "Example Sdn Bhd",
            "weight_kg": 10300,
            "quantity": 95,
        },
    ]

    result = compare_documents(documents)

    print("=" * 45)
    print("DOCUMENT DISCREPANCY TEST")
    print("=" * 45)

    print("Status:", result["status"])

    for item in result["discrepancies"]:

        print(
            "Mismatch:", item["field"],
            "| Difference:",
            item["difference_percent"],
        )

    print("Total discrepancies:",
          len(result["discrepancies"]))

    print("External AI requests: NO")
