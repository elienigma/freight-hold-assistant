import re

from collections import Counter
from decimal import Decimal
from pathlib import Path

import pymupdf as fitz

from src.config import EXPORT_DIR


NUMBER = r"\d[\d,]*(?:\.\d+)?"


def extract_number(value):

    return str(
        Decimal(value.replace(",", ""))
    )


def match_value(pattern, text):

    match = re.search(
        pattern,
        text,
        re.IGNORECASE | re.MULTILINE,
    )

    return match.group(1).strip() if match else None


def identify_document(text):

    title = text.strip().splitlines()[0].upper() if text.strip() else ""

    if title == "BILL OF LADING":
        return "bill_of_lading"

    if title == "COMMERCIAL INVOICE":
        return "invoice"

    if title == "PACKING LIST":
        return "packing_list"

    if title == "CUSTOMS DECLARATION FORM K1":
        return "declaration_k1"

    if title == "CUSTOMS DECLARATION FORM K2":
        return "declaration_k2"

    return None


def extract_fields(text, source, page=1):

    document_type = identify_document(text)

    if not document_type:
        return None

    result = {
        "source": source,
        "page": page,
        "document_type": document_type,
        "consignee": None,
        "buyer": None,
        "importer": None,
        "exporter": None,
        "weight_kg": None,
        "net_weight_kg": None,
        "quantity": None,
        "quantity_unit": None,
        "description": None,
        "invoice_reference": None,
        "verified": False,
        "review_required": True,
    }

    if document_type == "bill_of_lading":

        result["consignee"] = match_value(
            r"^CONSIGNEE[ \t]*\n([^\n]+)",
            text,
        )

        weight = match_value(
            rf"^GROSS WEIGHT[ \t]*\n({NUMBER})\s*KGS?\b",
            text,
        )

        if weight:
            result["weight_kg"] = extract_number(weight)

        packages = re.search(
            rf"^PACKAGES[ \t]*\n({NUMBER})\s+([A-Z]+)",
            text,
            re.I | re.M,
        )

        if packages:

            result["quantity"] = extract_number(
                packages.group(1)
            )

            result["quantity_unit"] = (
                packages.group(2).lower()
            )

        result["description"] = match_value(
            r"^Description of goods:\s*([^\n]+)",
            text,
        )

    elif document_type == "invoice":

        result["buyer"] = match_value(
            r"^BUYER[ \t]*\n([^\n]+)",
            text,
        )

        result["invoice_reference"] = match_value(
            r"^INVOICE NO\.[ \t]*\n([^\n]+)",
            text,
        )

        # Invoice item quantities must not be
        # assumed to represent carton quantities.

        lines = [
            line.strip()
            for line in text.splitlines()
            if line.strip()
        ]

        try:

            start = next(
                i for i, line in enumerate(lines)
                if line.lower() == "description"
            ) + 4

            end = next(
                i for i in range(start, len(lines))
                if lines[i].upper().startswith("TOTAL")
            )

            rows = lines[start:end]

            if rows and len(rows) % 4 == 0:

                quantities = []
                descriptions = []

                for i in range(0, len(rows), 4):

                    description, qty, price, amount = (
                        rows[i:i + 4]
                    )

                    if not all(
                        re.fullmatch(NUMBER, value)
                        for value in (qty, price, amount)
                    ):

                        raise ValueError("Invalid invoice row")

                    descriptions.append(description)

                    quantities.append(
                        Decimal(qty.replace(",", ""))
                    )

                result["quantity"] = str(
                    sum(quantities, Decimal("0"))
                )

                result["quantity_unit"] = "unspecified_items"

                result["description"] = "; ".join(
                    descriptions
                )

        except (StopIteration, ValueError):

            pass

    elif document_type == "packing_list":

        result["consignee"] = match_value(
            r"^CONSIGNEE[ \t]*\n([^\n]+)",
            text,
        )

        result["invoice_reference"] = match_value(
            r"^INVOICE REF\.[ \t]*\n([^\n]+)",
            text,
        )

        totals = re.search(
            rf"^TOTAL:\s*({NUMBER})\s+cartons"
            rf"\s+Net\s+({NUMBER})\s*kg"
            rf"\s+Gross\s+({NUMBER})\s*kg",
            text,
            re.I | re.M,
        )

        if totals:

            result["quantity"] = extract_number(
                totals.group(1)
            )

            result["quantity_unit"] = "cartons"

            result["net_weight_kg"] = extract_number(
                totals.group(2)
            )

            result["weight_kg"] = extract_number(
                totals.group(3)
            )

    elif document_type in (
        "declaration_k1",
        "declaration_k2",
    ):

        party_field = (
            "importer"
            if document_type == "declaration_k1"
            else "exporter"
        )

        result[party_field] = match_value(
            rf"^{party_field.upper()}[ \t]*\n([^\n]+)",
            text,
        )

        quantity = match_value(
            rf"^QUANTITY[ \t]*\n({NUMBER})",
            text,
        )

        if quantity:

            result["quantity"] = extract_number(
                quantity
            )

            result["quantity_unit"] = "unspecified_declared"

        result["description"] = match_value(
            r"^DESCRIPTION[ \t]*\n([^\n]+)",
            text,
        )

    return result


def extract_native_document(path):

    path = Path(path)

    results = []

    with fitz.open(path) as document:

        for number, page in enumerate(document, start=1):

            text = page.get_text().strip()

            if len(text) < 40:
                continue

            fields = extract_fields(
                text,
                path.name,
                number,
            )

            if fields:
                results.append(fields)

    return results


if __name__ == "__main__":

    counts = Counter()

    allowed_prefixes = {
        "BL", "INV", "PL", "K1", "K2",
    }

    for path in sorted(EXPORT_DIR.rglob("*.pdf")):

        prefix = path.stem.split("_")[0].upper()

        if prefix not in allowed_prefixes:
            continue

        try:

            documents = extract_native_document(path)

            if not documents:

                counts["unrecognized"] += 1
                continue

            for document in documents:

                counts[document["document_type"]] += 1

                for field in (
                    "consignee",
                    "buyer",
                    "importer",
                    "exporter",
                    "weight_kg",
                    "net_weight_kg",
                    "quantity",
                    "description",
                    "invoice_reference",
                ):

                    if document.get(field) is not None:

                        counts[f"field_{field}"] += 1

        except Exception:

            counts["extraction_failed"] += 1

    print("NATIVE DOCUMENT FIELD EXTRACTION")

    for key, value in sorted(counts.items()):

        print(f"{key}: {value}")

    print("Raw field values exported: NO")
    print("External AI requests: NO")
