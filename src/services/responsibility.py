from collections import defaultdict
from datetime import date
from decimal import Decimal


RESPONSIBILITY_RULES = {
    "import_permit_delay": "consignee",
    "import_duty_funding_delay": "consignee",
    "import_classification_delay": "consignee",
    "export_document_delay": "exporter",
    "export_permit_delay": "exporter",
    "carrier_rollover": "carrier",
    "carrier_empty_shortage": "carrier",
    "terminal_congestion": "carrier_or_terminal",
    "company_haulier_delay": "company",
}


def attribute_responsibility(calculation, periods):

    verified_periods = []

    for period in periods:

        if period.get("verified") is not True:
            continue

        cause = period.get("cause")

        if cause not in RESPONSIBILITY_RULES:
            continue

        if not period.get("evidence"):
            continue

        try:

            start = date.fromisoformat(
                period["start_date"]
            )

            end = date.fromisoformat(
                period["end_date"]
            )

        except (ValueError, KeyError, TypeError):
            continue

        if end <= start:
            continue

        verified_periods.append({
            "start": start,
            "end": end,
            "cause": cause,
            "party": RESPONSIBILITY_RULES[cause],
            "evidence": period["evidence"],
        })

    breakdown = []

    party_days = defaultdict(int)
    party_amounts = defaultdict(Decimal)

    for original in calculation["breakdown"]:

        row = dict(original)

        current = date.fromisoformat(row["date"])

        matches = [
            period
            for period in verified_periods
            if period["start"] <= current < period["end"]
        ]

        if len(matches) == 1:

            match = matches[0]

            row["cause"] = match["cause"]
            row["responsible_party"] = match["party"]
            row["responsibility_evidence"] = [
                match["evidence"],
                "POL-01 v2, page 2",
            ]

        elif len(matches) > 1:

            row["cause"] = "overlapping_evidence"
            row["responsible_party"] = "unverified"
            row["responsibility_evidence"] = []

        else:

            row["cause"] = "unverified"
            row["responsible_party"] = "unverified"
            row["responsibility_evidence"] = []

        party = row["responsible_party"]

        party_days[party] += 1
        party_amounts[party] += Decimal(row["rate"])

        breakdown.append(row)

    unverified = party_days.get("unverified", 0)

    return {
        "breakdown": breakdown,
        "responsibility_days": dict(party_days),
        "responsibility_amounts_myr": {
            party: str(
                amount.quantize(Decimal("0.01"))
            )
            for party, amount in party_amounts.items()
        },
        "unverified_days": unverified,
        "status": (
            "no_chargeable_days"
            if not breakdown
            else "fully_attributed"
            if unverified == 0
            else "partially_attributed"
            if unverified < len(breakdown)
            else "unverified"
        ),
        "manual_review_required": True,
    }

def allocate_proportionally(total_amount, party_days):

    total = Decimal(str(total_amount))

    if not total.is_finite() or total < 0:
        raise ValueError("Invalid total amount")

    if any(
        type(days) is not int or days < 0
        for days in party_days.values()
    ):
        raise ValueError("Invalid day count")

    total_days = sum(party_days.values())

    if total_days == 0:

        if total != 0:
            raise ValueError("Amount without chargeable days")

        return {}

    remaining = total.quantize(Decimal("0.01"))

    allocations = {}

    parties = sorted(
        party for party in party_days
        if party_days[party] > 0
    )

    for index, party in enumerate(parties):

        if index == len(parties) - 1:

            amount = remaining

        else:

            amount = (
                total * Decimal(party_days[party])
                / Decimal(total_days)
            ).quantize(Decimal("0.01"))

            amount = min(amount, remaining)

        allocations[party] = str(amount)

        remaining -= amount

    return allocations

def allocate_by_cause(calculation, responsibility):

    cause_days = defaultdict(int)

    for row in responsibility["breakdown"]:

        party = row.get(
            "responsible_party",
            "unverified",
        )

        cause = row.get(
            "cause",
            "unverified",
        )

        if party == "unverified":

            cause = "unverified"

        key = f"{party}|{cause}"

        cause_days[key] += 1

    if sum(cause_days.values()) != calculation["chargeable_days"]:

        raise ValueError(
            "Chargeable day count mismatch"
        )

    allocations = allocate_proportionally(
        calculation["total_amount"],
        dict(cause_days),
    )

    results = []

    for key, amount in allocations.items():

        party, cause = key.split("|", 1)

        results.append({
            "responsible_party": party,
            "cause": cause,
            "chargeable_days": cause_days[key],
            "allocated_amount_myr": amount,
            "policy": "POL-01 v2, page 1",
            "manual_review_required": True,
        })

    return results


if __name__ == "__main__":

    from src.services.demurrage import calculate_dd

    calculation = calculate_dd(
        "2026-11-01",
        "2026-11-15",
        7,
        [
            {"up_to": None, "daily_rate": "100"}
        ],
        include_start_date=True,
        exclude_end_date=True,
    )

    periods = [
        {
            "start_date": "2026-11-08",
            "end_date": "2026-11-11",
            "cause": "import_permit_delay",
            "verified": True,
            "evidence": "Synthetic permit evidence",
        },
        {
            "start_date": "2026-11-11",
            "end_date": "2026-11-13",
            "cause": "terminal_congestion",
            "verified": True,
            "evidence": "Synthetic terminal evidence",
        },
    ]

    result = attribute_responsibility(
        calculation,
        periods,
    )

    print("SYNTHETIC RESPONSIBILITY TEST")
    print("Status:", result["status"])
    print("Days:", result["responsibility_days"])
    print("Amounts:", result["responsibility_amounts_myr"])
    print("Unverified days:", result["unverified_days"])
