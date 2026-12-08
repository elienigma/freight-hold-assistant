from datetime import date
from collections import Counter

from src.config import SCENARIO_DATE
from src.services.shipments import ShipmentRepository
from src.services.hold_analysis import (
    normalize_status,
    PENDING_STATUSES,
    APPROVED_STATUSES,
)


def extract_delay_evidence(shipment):

    candidates = []
    missing = []

    scenario = date.fromisoformat(
        str(SCENARIO_DATE)
    )

    direction = shipment["job"]["direction"]

    def inspect_records(
        records,
        category,
        status_field,
        start_field,
        end_field,
        source,
    ):

        for row in records:

            status = normalize_status(
                row.get(status_field)
            )

            if status not in (
                PENDING_STATUSES | APPROVED_STATUSES
            ):

                missing.append(
                    f"Unknown {category} status"
                )

                continue

            start_value = row.get(start_field)
            end_value = row.get(end_field)

            if not start_value:

                missing.append(
                    f"Missing {category} starting date"
                )

                continue

            if status in APPROVED_STATUSES:

                if not end_value:

                    missing.append(
                        f"Missing {category} approval date"
                    )

                    continue

            elif end_value:

                missing.append(
                    f"Conflicting {category} status and approval date"
                )

                continue

            try:

                start = date.fromisoformat(
                    str(start_value)
                )

                end = (
                    date.fromisoformat(str(end_value))
                    if end_value
                    else scenario
                )

                if end < start or end > scenario:

                    raise ValueError("Invalid period")

            except (ValueError, TypeError):

                missing.append(
                    f"Invalid {category} date range"
                )

                continue

            if end == start:
                continue

            candidates.append({
                "category": category,
                "direction": direction,
                "status": status,
                "start_date": start.isoformat(),
                "end_date": end.isoformat(),
                "elapsed_days": (end - start).days,
                "cause": (
                    f"{category}_approval_waiting"
                ),
                "evidence": source,
                "date_basis": (
                    f"{start_field} to {end_field}"
                    if end_value
                    else f"{start_field} to scenario date"
                ),
                "verified": False,
                "responsible_party": "unverified",
                "open_period": not bool(end_value),
                "review_reason": (
                    "Approval waiting period does not "
                    "independently establish delay causation "
                    "or financial responsibility"
                ),
            })

    inspect_records(
        shipment["customs"],
        "customs",
        "CUSSTATUS",
        "SUBMITDT",
        "APPRDT",
        "SE16_CUSREF.txt",
    )

    inspect_records(
        shipment["permits"],
        "permit",
        "STATUS",
        "APPLDT",
        "APPRDT",
        "SE16_PRMMST.txt",
    )

    return {
        "job_id": shipment["job"]["job_id"],
        "candidate_periods": candidates,
        "missing_evidence": sorted(set(missing)),
        "verified_periods": [],
        "tracker_available": bool(
            shipment["tracker"]
        ),
        "manual_review_required": True,
        "customer_reply_allowed": False,
    }


if __name__ == "__main__":

    repository = ShipmentRepository()

    counts = Counter()

    for job_id in repository.jobs:

        shipment = repository.get_shipment(job_id)

        result = extract_delay_evidence(shipment)

        counts["shipments_analyzed"] += 1

        if result["candidate_periods"]:

            counts["shipments_with_candidates"] += 1

        if result["missing_evidence"]:

            counts["shipments_with_missing_evidence"] += 1

        for period in result["candidate_periods"]:

            counts[
                period["category"] + "_periods"
            ] += 1

            if period["open_period"]:

                counts["open_periods"] += 1

        counts["verified_periods"] += len(
            result["verified_periods"]
        )

    print("DELAY EVIDENCE EXTRACTION")

    for key, value in sorted(counts.items()):

        print(f"{key}: {value}")

    print("External AI requests: NO")
