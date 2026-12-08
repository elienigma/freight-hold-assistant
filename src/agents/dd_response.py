from src.services.dd_report import DDReportService


class DDResponse:

    def __init__(self, repository=None):

        self.service = DDReportService(
            repository=repository
        )

    def investigate(self, reference):

        report = self.service.investigate(reference)

        calculation = report.get("calculation", {})

        status = report.get("status")

        if status != "calculated":

            return {
                "status": "manual_review",
                "answer": (
                    "A complete D&D calculation "
                    "could not be established. "
                    "Additional shipment evidence "
                    "requires manual review."
                ),
                "citations": [],
            }

        answer = "\n".join([
            "D&D INVESTIGATION",
            "",
            f"Shipment: {report['job_id']}",
            f"Direction: {calculation['direction']}",
            f"Carrier code: {calculation['carrier_code']}",
            "",
            "FINANCIAL RECONCILIATION",
            "",
            "Calculated D&D: RM "
            + calculation["calculated_dd_myr"],
            "Recorded D&D: RM "
            + calculation["recorded_dd_myr"],
            "Difference: RM "
            + calculation["charge_difference_myr"],
            "Recorded storage: RM "
            + calculation["recorded_storage_myr"],
            "Reconciliation: "
            + calculation["reconciliation_status"],
            "",
            "DELAY RESPONSIBILITY",
            "",
            "Chargeable container-days: "
            + str(report["total_chargeable_container_days"]),
            "Unverified container-days: "
            + str(report["unverified_container_days"]),
            "Unverified responsibility amount: RM "
            + report["unverified_amount_myr"],
            "Candidate approval periods: "
            + str(len(report["delay_candidates"])),
            "Tracker observations: "
            + str(len(report["tracker_observations"])),
            "",
            "Financial responsibility is not confirmed.",
            "Carrier identification is provisional.",
            calculation["calculation_assumption"],
            "Human review is required.",
            "Customer delivery is not authorized.",
        ])

        citations = [
            {
                "citation": "LEGACY_CONTAINER_LIST.csv",
                "text": "Container movement dates and size.",
                "source_type": "shipment_record",
            },
            {
                "citation": "LEGACY_CHARGES.csv",
                "text": "Recorded D&D and storage charges.",
                "source_type": "shipment_record",
            },
            {
                "citation": "REF_carrier_free_time_and_tariff.csv",
                "text": "Carrier free time and tariff rates.",
                "source_type": "tariff_record",
            },
            {
                "citation": "TAR-01 v3, page 1",
                "text": "Carrier free-time calculation guidance.",
                "source_type": "current_procedure",
                "doc_code": "TAR-01",
                "version": "3",
                "page": 1,
            },
            {
                "citation": "POL-01 v2, page 1",
                "text": "Cause-based proportional allocation guidance.",
                "source_type": "current_procedure",
                "doc_code": "POL-01",
                "version": "2",
                "page": 1,
            },
        ]

        return {
            "status": "answered",
            "answer": answer,
            "citations": citations,
        }
