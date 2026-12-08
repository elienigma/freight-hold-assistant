import csv

from datetime import datetime
from pathlib import Path

from src.config import COMPANY_DIR, SCENARIO_DATE


def parse_date(value):

    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):

        try:
            return datetime.strptime(
                str(value), fmt
            ).date()

        except ValueError:
            continue

    raise ValueError("Unsupported date format")


class ProcedureRegistry:

    def __init__(self, directory=None):

        self.directory = Path(
            directory or COMPANY_DIR / "procedures"
        )

        self.register = (
            self.directory /
            "PROCEDURE_REGISTER.csv"
        )

        self.records = []
        self.current = {}
        self.excluded = []

        self.load()

    def load(self):

        scenario = parse_date(SCENARIO_DATE)

        with self.register.open(
            encoding="utf-8-sig",
            newline="",
        ) as file:

            for row in csv.DictReader(file):

                record = {
                    "doc_code": row["doc_code"],
                    "version": int(row["version"]),
                    "title": row["title"],
                    "effective_date": parse_date(
                        row["effective_date"]
                    ).isoformat(),
                    "status": row["status"],
                    "file": row["file"],
                }

                self.records.append(record)

                if (
                    record["status"].lower() != "current"
                    or parse_date(
                        record["effective_date"]
                    ) > scenario
                ):

                    self.excluded.append(record)
                    continue

                path = (
                    self.directory / record["file"]
                ).resolve()

                if not path.is_relative_to(
                    self.directory.resolve()
                ):
                    raise ValueError(
                        "Unsafe procedure file path"
                    )

                if not path.is_file():
                    raise FileNotFoundError(
                        "Registered procedure missing"
                    )

                code = record["doc_code"]

                if code in self.current:
                    raise ValueError(
                        "Conflicting current versions"
                    )

                self.current[code] = record

    def get_current(self, doc_code):

        return self.current.get(
            doc_code.strip().upper()
        )

    def list_current(self):

        return [
            self.current[code]
            for code in sorted(self.current)
        ]


if __name__ == "__main__":

    registry = ProcedureRegistry()

    print("=" * 45)
    print("PROCEDURE VERSION REGISTRY")
    print("=" * 45)

    print("Registered documents:", len(registry.records))
    print("Current procedures:", len(registry.current))
    print("Excluded versions:", len(registry.excluded))

    for record in registry.list_current():

        print(
            record["doc_code"],
            "v" + str(record["version"]),
            record["title"],
        )

    print("External AI requests: NO")
