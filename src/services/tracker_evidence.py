import re
from collections import Counter

from src.config import EXPORT_DIR
from src.ingestion.tracker import extract_tracker
from src.services.shipments import ShipmentRepository


CATEGORY_PATTERNS = {
    "permit_issue": r"\bpermit\b",
    "customs_issue": r"\bcustoms\b",
    "duty_payment": r"\b(duty|payment|funding)\b",
    "document_mismatch": r"\b(mismatch|amendment)\b",
    "export_vgm": r"\bvgm\b",
    "carrier_rollover": r"\b(rolled|rollover)\b",
    "vessel_issue": r"\bvessel\b",
    "terminal_congestion": r"\bcongestion\b",
    "haulier_issue": r"\b(haulier|truck)\b",
    "general_delay": r"\b(delay|delayed|hold|pending)\b",
}


REMARK_HEADERS = {
    "remarks",
    "remark",
    "notes",
    "note",
    "status",
    "status / remarks",
    "status/remarks",
    "status / notes",
    "comments",
}


JOB_HEADERS = {
    "job",
    "job no",
    "jobno",
    "job number",
    "job no.",
    "job id",
    "job reference",
}


def normalize_header(value):

    return re.sub(
        r"\s+",
        " ",
        str(value or "").strip().lower(),
    )


class TrackerEvidenceExtractor:

    def __init__(self, workbook=None):

        self.workbook = workbook or extract_tracker(
            EXPORT_DIR / "Ops_Tracker.xlsx"
        )

        self.layouts = self.detect_layouts()

    def detect_layouts(self):

        layouts = {}

        for sheet, rows in self.workbook.items():

            for row in rows:

                headers = [
                    normalize_header(value)
                    for value in row["values"]
                ]

                job_columns = [
                    i for i, value in enumerate(headers)
                    if value in JOB_HEADERS
                ]

                remark_columns = [
                    i for i, value in enumerate(headers)
                    if value in REMARK_HEADERS
                ]

                if job_columns and remark_columns:

                    layouts[sheet] = {
                        "header_row": row["row_number"],
                        "job_column": job_columns[0],
                        "remark_columns": remark_columns,
                    }

                    break

        return layouts

    def extract(self, shipment):

        observations = []

        job_id = str(
            shipment["job"]["job_id"]
        ).strip().upper()

        for row in shipment["tracker"]:

            sheet = row["sheet"]

            layout = self.layouts.get(sheet)

            if not layout:
                continue

            if row["row_number"] <= layout["header_row"]:
                continue

            values = row["values"]

            job_column = layout["job_column"]

            if job_column >= len(values):
                continue

            row_job = str(
                values[job_column] or ""
            ).strip().upper()

            if row_job != job_id:
                continue

            remarks = " ".join(
                str(values[i] or "")
                for i in layout["remark_columns"]
                if i < len(values)
            )

            categories = [
                category
                for category, pattern
                in CATEGORY_PATTERNS.items()
                if re.search(
                    pattern,
                    remarks,
                    re.IGNORECASE,
                )
            ]

            for category in categories:

                observations.append({
                    "category": category,
                    "source": "Ops_Tracker.xlsx",
                    "sheet": sheet,
                    "row_number": row["row_number"],
                    "evidence_type": "keyword_observation",
                    "verified": False,
                    "start_date": None,
                    "end_date": None,
                    "responsible_party": "unverified",
                    "review_required": True,
                })

        return {
            "job_id": job_id,
            "observations": observations,
            "verified_periods": [],
            "manual_review_required": True,
        }


if __name__ == "__main__":

    repository = ShipmentRepository()

    extractor = TrackerEvidenceExtractor()

    counts = Counter()

    print("TRACKER EVIDENCE EXTRACTION")

    print("\nDetected worksheet layouts:")

    for sheet, layout in extractor.layouts.items():

        print(sheet, layout)

    print("\nUndetected worksheet layouts:")

    for sheet in extractor.workbook:

        if sheet not in extractor.layouts:

            print(sheet)

    for job_id in repository.jobs:

        result = extractor.extract(
            repository.get_shipment(job_id)
        )

        counts["shipments_analyzed"] += 1

        if result["observations"]:

            counts["shipments_with_observations"] += 1

        for observation in result["observations"]:

            counts[observation["category"]] += 1

        counts["verified_periods"] += len(
            result["verified_periods"]
        )

    print("\nEvidence summary:")

    for key, value in sorted(counts.items()):

        print(f"{key}: {value}")

    print("\nRaw remarks exported: NO")
    print("External AI requests: NO")
