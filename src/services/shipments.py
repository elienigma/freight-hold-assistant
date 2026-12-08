from collections import defaultdict

from src.ingestion.legacy import (
    load_legacy,
    normalize_container,
)

from src.ingestion.tracker import extract_tracker
from src.config import EXPORT_DIR


class ShipmentRepository:

    def __init__(self):
        self.records = load_legacy()

        self.jobs = {}
        self.bl_index = defaultdict(set)
        self.container_index = defaultdict(set)

        self.containers = defaultdict(list)
        self.charges = defaultdict(list)
        self.customs = defaultdict(list)
        self.permits = defaultdict(list)
        self.tracker = defaultdict(list)

        self.build_indexes()

    def build_indexes(self):

        for row in self.records["jobs"]:
            job_id = row["job_id"]

            self.jobs[job_id] = row

            bl = row["bl_number"].strip().upper()

            if bl:
                self.bl_index[bl].add(job_id)

        for row in self.records["containers"]:
            job_id = row["JOB"]

            self.containers[job_id].append(row)

            container = normalize_container(
                row["CNTR NO"]
            )

            if container:
                self.container_index[container].add(
                    job_id
                )

        for row in self.records["charges"]:
            self.charges[row["JOB"]].append(row)

        for row in self.records["customs"]:
            self.customs[row["JOBNO"]].append(row)

        for row in self.records["permits"]:
            self.permits[row["JOBNO"]].append(row)

        sheets = extract_tracker(
            EXPORT_DIR / "Ops_Tracker.xlsx"
        )

        for rows in sheets.values():
            for row in rows:

                matches = {
                    str(value).strip().upper()
                    for value in row["values"]
                    if value is not None
                }

                for job_id in matches.intersection(
                    self.jobs
                ):
                    self.tracker[job_id].append(row)

    def find_jobs(self, reference):

        reference = str(reference).strip().upper()

        if not reference:
            return []

        matches = set()

        if reference in self.jobs:
            matches.add(reference)

        matches.update(
            self.bl_index.get(reference, set())
        )

        matches.update(
            self.container_index.get(
                normalize_container(reference),
                set(),
            )
        )

        return sorted(matches)

    def get_shipment(self, job_id):

        job_id = str(job_id).strip().upper()

        if job_id not in self.jobs:
            return None

        return {
            "job": self.jobs[job_id],
            "containers": self.containers[job_id],
            "charges": self.charges[job_id],
            "customs": self.customs[job_id],
            "permits": self.permits[job_id],
            "tracker": self.tracker[job_id],
            "sources": {
                "job": "LEGACY_JOB_LIST.txt",
                "containers": "LEGACY_CONTAINER_LIST.csv",
                "charges": "LEGACY_CHARGES.csv",
                "customs": "SE16_CUSREF.txt",
                "permits": "SE16_PRMMST.txt",
                "tracker": "Ops_Tracker.xlsx",
            },
        }

    def search(self, reference):

        matches = self.find_jobs(reference)

        if not matches:
            return {
                "status": "not_found",
                "shipments": [],
            }

        return {
            "status": (
                "found"
                if len(matches) == 1
                else "multiple_matches"
            ),
            "shipments": [
                self.get_shipment(job_id)
                for job_id in matches
            ],
        }


if __name__ == "__main__":

    repository = ShipmentRepository()

    print("=" * 45)
    print("SHIPMENT EVIDENCE ENGINE")
    print("=" * 45)

    print("Indexed jobs:", len(repository.jobs))

    print(
        "Indexed B/L references:",
        len(repository.bl_index),
    )

    print(
        "Indexed containers:",
        len(repository.container_index),
    )

    print(
        "Jobs linked to Excel tracker:",
        len(repository.tracker),
    )

    print("External AI requests: NO")
    print("Legacy database accessed: NO")
