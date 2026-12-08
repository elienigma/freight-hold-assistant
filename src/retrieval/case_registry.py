import csv
import re

from datetime import datetime
from pathlib import Path

from src.config import COMPANY_DIR, SCENARIO_DATE


def parse_case_date(value):

    for pattern in (
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d.%m.%Y",
    ):

        try:

            return datetime.strptime(
                str(value).strip(),
                pattern,
            ).date()

        except ValueError:

            continue

    raise ValueError("Invalid case date")


class CaseRegistry:

    def __init__(self, directory=None):

        self.directory = Path(
            directory or COMPANY_DIR / "closed_cases"
        ).resolve()

        self.records = []
        self.excluded = []

        self.load()

    def load(self):

        self.records = []
        self.excluded = []

        index = self.directory / "CASE_INDEX.csv"

        scenario_date = parse_case_date(
            SCENARIO_DATE
        )

        seen = set()

        with index.open(
            encoding="utf-8-sig",
            newline="",
        ) as handle:

            for row in csv.DictReader(handle):

                case_id = row["case_id"].strip()

                if not re.fullmatch(
                    r"CC-\d{4}-\d{3}",
                    case_id,
                ):

                    self.excluded.append(
                        "invalid_case_id"
                    )

                    continue

                if case_id in seen:

                    raise ValueError(
                        "Duplicate historical case ID"
                    )

                seen.add(case_id)

                try:

                    closed_date = parse_case_date(
                        row["closed_date"]
                    )

                except ValueError:

                    self.excluded.append(
                        "invalid_date"
                    )

                    continue

                if closed_date > scenario_date:

                    self.excluded.append(
                        "future_case"
                    )

                    continue

                filename = row["file"].strip()

                path = (
                    self.directory / filename
                ).resolve()

                if (
                    not path.is_relative_to(
                        self.directory
                    )
                    or not path.is_file()
                    or path.suffix.lower() != ".pdf"
                ):

                    self.excluded.append(
                        "invalid_source"
                    )

                    continue

                self.records.append({
                    "case_id": case_id,
                    "closed_date": closed_date.isoformat(),
                    "direction": row["direction"].strip(),
                    "file": filename,
                    "source_type": "historical_case",
                    "authoritative_policy": False,
                    "current_shipment_evidence": False,
                    "review_required": True,
                })

    def list_cases(self):

        return sorted(
            self.records,
            key=lambda item: item["case_id"],
        )

    def get_case(self, case_id):

        return next(
            (
                item for item in self.records
                if item["case_id"] == case_id
            ),
            None,
        )


if __name__ == "__main__":

    from collections import Counter

    registry = CaseRegistry()

    print("=" * 45)
    print("HISTORICAL CASE REGISTRY")
    print("=" * 45)

    print("Registered cases:", len(registry.records))

    print("Excluded cases:", len(registry.excluded))

    print(
        "Exclusion reasons:",
        dict(Counter(registry.excluded)),
    )

    print(
        "Case directions:",
        dict(Counter(
            item["direction"]
            for item in registry.records
        )),
    )

    print("Authoritative policy: NO")
    print("Current shipment evidence: NO")
    print("External AI requests: NO")
