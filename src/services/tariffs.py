import csv

from collections import defaultdict
from datetime import date
from decimal import Decimal

from src.config import EXPORT_DIR
from src.services.demurrage import calculate_dd


class TariffRepository:

    def __init__(self, path=None):

        self.path = path or (
            EXPORT_DIR /
            "REF_carrier_free_time_and_tariff.csv"
        )

        self.carriers = defaultdict(list)

        self.load()

    def load(self):

        with open(
            self.path,
            encoding="utf-8-sig",
            newline="",
        ) as file:

            for row in csv.DictReader(file):

                code = (
                    row.get("carrier_code") or ""
                ).strip().upper()

                if not code:
                    continue

                if not row.get("valid_from"):
                    if code.startswith("PORT STORAGE"):
                        continue

                    raise ValueError(
                        "Invalid carrier tariff record"
                    )

                self.carriers[code].append({
                    "carrier": row["carrier"],
                    "import_free": int(
                        row["import_combined_free_days"]
                    ),
                    "export_free": int(
                        row["export_empty_detention_free_days"]
                    ),
                    "tier": row["tier_days"],
                    "rate_20": Decimal(
                        row["rate_20ft_RM_per_day"]
                    ),
                    "rate_40": Decimal(
                        row["rate_40ft_RM_per_day"]
                    ),
                    "valid_from": date.fromisoformat(
                        row["valid_from"]
                    ),
                })

    def get_tariff(
        self,
        carrier_code,
        container_size,
        direction,
        effective_date,
    ):

        carrier_code = carrier_code.strip().upper()
        direction = direction.strip().lower()
        size = str(container_size).strip()

        if direction not in ("import", "export"):
            raise ValueError("Invalid shipment direction")

        if size not in ("20", "40"):
            raise ValueError("Unsupported container size")

        effective = date.fromisoformat(effective_date)

        candidates = [
            row
            for row in self.carriers.get(
                carrier_code, []
            )
            if row["valid_from"] <= effective
        ]

        if not candidates:
            raise ValueError(
                "No applicable carrier tariff"
            )

        latest = max(
            row["valid_from"]
            for row in candidates
        )

        rows = [
            row for row in candidates
            if row["valid_from"] == latest
        ]

        rows.sort(
            key=lambda row: (
                float("inf")
                if row["tier"].lower() == "thereafter"
                else int(row["tier"])
            )
        )

        free_field = (
            "import_free"
            if direction == "import"
            else "export_free"
        )

        free_values = {
            row[free_field] for row in rows
        }

        if len(free_values) != 1:
            raise ValueError(
                "Conflicting free-time rules"
            )

        rate_field = (
            "rate_20" if size == "20"
            else "rate_40"
        )

        bands = []

        for row in rows:

            limit = (
                None
                if row["tier"].lower() == "thereafter"
                else int(row["tier"])
            )

            bands.append({
                "up_to": limit,
                "daily_rate": str(row[rate_field]),
            })

        return {
            "carrier_code": carrier_code,
            "carrier": rows[0]["carrier"],
            "container_size": size,
            "direction": direction,
            "free_days": free_values.pop(),
            "tariff_bands": bands,
            "valid_from": latest.isoformat(),
            "currency": "MYR",
            "source": self.path.name,
        }

    def calculate(
        self,
        carrier_code,
        container_size,
        direction,
        start_date,
        end_date,
    ):

        tariff = self.get_tariff(
            carrier_code,
            container_size,
            direction,
            start_date,
        )

        result = calculate_dd(
            start_date,
            end_date,
            tariff["free_days"],
            tariff["tariff_bands"],
        )

        result["tariff"] = tariff

        return result


if __name__ == "__main__":

    repository = TariffRepository()

    print("=" * 45)
    print("CARRIER TARIFF ENGINE")
    print("=" * 45)

    print("Carriers loaded:", len(repository.carriers))

    for code in sorted(repository.carriers):
        print(
            code,
            len(repository.carriers[code]),
            "tariff records",
        )

    result = repository.calculate(
        carrier_code="MRDN",
        container_size="20",
        direction="import",
        start_date="2026-11-01",
        end_date="2026-11-20",
    )

    print("\nREFERENCE TARIFF TEST")
    print("Elapsed days:", result["elapsed_days"])
    print("Free days:", result["free_days"])
    print("Chargeable days:", result["chargeable_days"])
    print("Total amount: RM", result["total_amount"])
    print("External AI requests: NO")
