from collections import Counter
from decimal import Decimal

from src.services.shipments import ShipmentRepository
from src.services.dd_investigation import DDInvestigator
from src.services.delay_evidence import extract_delay_evidence
from src.services.tracker_evidence import TrackerEvidenceExtractor
from src.services.responsibility import (
    attribute_responsibility,
    allocate_by_cause,
)


class DDReportService:

    def __init__(self, repository=None):

        self.repository = (
            repository or ShipmentRepository()
        )

        self.investigator = DDInvestigator(
            repository=self.repository
        )

        self.tracker = TrackerEvidenceExtractor()

    def investigate(self, reference):

        matches = self.repository.find_jobs(reference)

        if len(matches) != 1:

            return {
                "status": "manual_review",
                "reason": "Missing or ambiguous reference",
                "customer_reply_allowed": False,
            }

        shipment = self.repository.get_shipment(
            matches[0]
        )

        calculation = self.investigator.investigate(
            matches[0]
        )

        delay = extract_delay_evidence(shipment)

        tracker = self.tracker.extract(shipment)

        allocations = []

        total_chargeable_days = 0
        total_unverified_days = 0

        for container in calculation.get(
            "containers", []
        ):

            # Candidate observations are not verified
            # evidence and must not assign liability.

            responsibility = attribute_responsibility(
                container,
                [],
            )

            cause_allocations = allocate_by_cause(
                container,
                responsibility,
            )

            total_chargeable_days += (
                container["chargeable_days"]
            )

            total_unverified_days += (
                responsibility["unverified_days"]
            )

            allocations.append({
                "container": container["container"],
                "chargeable_days": (
                    container["chargeable_days"]
                ),
                "amount_myr": container["total_amount"],
                "responsibility_status": (
                    responsibility["status"]
                ),
                "daily_breakdown": (
                    responsibility["breakdown"]
                ),
                "cause_allocations": cause_allocations,
            })

        unverified_amount = sum(
            (
                Decimal(row["allocated_amount_myr"])
                for container in allocations
                for row in container["cause_allocations"]
                if row["responsible_party"] == "unverified"
            ),
            Decimal("0.00"),
        )

        return {
            "status": calculation["status"],
            "job_id": matches[0],
            "calculation": calculation,
            "delay_candidates": (
                delay["candidate_periods"]
            ),
            "tracker_observations": (
                tracker["observations"]
            ),
            "missing_evidence": (
                delay["missing_evidence"]
            ),
            "verified_delay_periods": 0,
            "total_chargeable_container_days": (
                total_chargeable_days
            ),
            "unverified_container_days": (
                total_unverified_days
            ),
            "unverified_amount_myr": str(
                unverified_amount.quantize(
                    Decimal("0.01")
                )
            ),
            "container_allocations": allocations,
            "responsibility_confirmed": False,
            "manual_review_required": True,
            "customer_reply_allowed": False,
        }


if __name__ == "__main__":

    service = DDReportService()

    counts = Counter()

    for job_id in service.repository.jobs:

        result = service.investigate(job_id)

        counts["shipments_analyzed"] += 1

        counts[result["status"]] += 1

        if result.get("delay_candidates"):

            counts["with_delay_candidates"] += 1

        if result.get("tracker_observations"):

            counts["with_tracker_observations"] += 1

        if result.get("responsibility_confirmed"):

            counts["responsibility_confirmed"] += 1

        if result.get("customer_reply_allowed"):

            counts["customer_replies_allowed"] += 1

    print("CONSOLIDATED DD INVESTIGATION")

    for key, value in sorted(counts.items()):

        print(f"{key}: {value}")

    print("External AI requests: NO")
