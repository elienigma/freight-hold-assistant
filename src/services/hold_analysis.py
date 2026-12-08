import re

from src.services.shipments import ShipmentRepository


PENDING_STATUSES = {
    "SUB",
    "PND",
    "PENDING",
    "HOLD",
    "HLD",
    "REJECTED",
    "QUERY",
    "QRY",
    "NOT APPROVED",
    "AWAITING APPROVAL",
}

APPROVED_STATUSES = {
    "APR",
    "REL",
    "APPROVED",
    "RELEASED",
    "CLEARED",
}


def normalize_status(value):

    return re.sub(
        r"\s+",
        " ",
        str(value or "").strip().upper(),
    )


def analyze_shipment(shipment):

    findings = []
    missing = []
    timeline = []

    job = shipment["job"]
    job_id = job["job_id"]

    for row in shipment["customs"]:

        status = normalize_status(
            row.get("CUSSTATUS")
        )

        if status in PENDING_STATUSES:

            findings.append({
                "category": "customs",
                "reason": "Customs clearance unresolved",
                "status": status,
                "source": "SE16_CUSREF.txt",
                "reference": row.get("FORMNO"),
            })

        elif status not in APPROVED_STATUSES:

            missing.append(
                "Customs status requires interpretation"
            )

        for field, event in (
            ("SUBMITDT", "Customs submitted"),
            ("APPRDT", "Customs approved"),
        ):

            if row.get(field):

                timeline.append({
                    "date": row[field],
                    "event": event,
                    "source": "SE16_CUSREF.txt",
                })

    if not shipment["customs"]:

        missing.append(
            "Customs records unavailable"
        )

    for row in shipment["permits"]:

        status = normalize_status(
            row.get("STATUS")
        )

        if status in PENDING_STATUSES:

            findings.append({
                "category": "permit",
                "reason": "Permit approval unresolved",
                "status": status,
                "source": "SE16_PRMMST.txt",
                "reference": row.get("PRMNO"),
            })

        elif status not in APPROVED_STATUSES:

            missing.append(
                "Permit status requires interpretation"
            )

    for row in shipment["containers"]:

        for field, event in (
            ("DISCH", "Container discharged"),
            ("GATE OUT", "Container gate out"),
            ("GATE IN", "Container gate in"),
            ("EMPTY RTN", "Empty container returned"),
        ):

            if row.get(field):

                timeline.append({
                    "date": row[field],
                    "event": event,
                    "source": "LEGACY_CONTAINER_LIST.csv",
                    "reference": row.get("CNTR NO"),
                })

    if not shipment["tracker"]:

        missing.append(
            "No matching operational tracker entry"
        )

    if not shipment["containers"]:

        missing.append(
            "Container records unavailable"
        )

    missing.append(
        "Document and email evidence not yet reviewed"
    )

    missing.append(
        "Permit applicability not yet verified"
    )

    return {
        "job_id": job_id,
        "shipment_status": job.get("status"),
        "analysis_status": (
            "candidate_causes_found"
            if findings
            else "insufficient_evidence"
        ),
        "findings": findings,
        "timeline": timeline,
        "missing_evidence": sorted(set(missing)),
        "manual_review_required": True,
        "customer_reply_allowed": False,
    }


if __name__ == "__main__":

    repository = ShipmentRepository()

    results = [
        analyze_shipment(
            repository.get_shipment(job_id)
        )
        for job_id in repository.jobs
    ]

    print("=" * 45)
    print("SHIPMENT HOLD ANALYSIS")
    print("=" * 45)

    print("Shipments analyzed:", len(results))

    print(
        "Candidate causes identified:",
        sum(
            bool(row["findings"])
            for row in results
        ),
    )

    print(
        "Insufficient evidence:",
        sum(
            not row["findings"]
            for row in results
        ),
    )

    print(
        "Manual review required:",
        sum(
            row["manual_review_required"]
            for row in results
        ),
    )

    print("Customer replies sent: 0")
    print("External AI requests: NO")
