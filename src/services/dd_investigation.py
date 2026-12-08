from decimal import Decimal

from src.config import SCENARIO_DATE
from src.services.shipments import ShipmentRepository
from src.services.tariffs import TariffRepository
from src.services.demurrage import calculate_dd


class DDInvestigator:

    def __init__(self, repository=None, tariffs=None):

        self.repository = (
            repository or ShipmentRepository()
        )

        self.tariffs = (
            tariffs or TariffRepository()
        )

    def identify_carrier(self, shipment):

        bl = str(
            shipment["job"].get("bl_number", "")
        ).strip().upper()

        prefix = bl[:4]

        if prefix in self.tariffs.carriers:
            return prefix

        return None

    def investigate(self, reference):

        matches = self.repository.find_jobs(reference)

        if len(matches) != 1:

            return {
                "status": "manual_review",
                "reason": "Missing or ambiguous shipment",
            }

        shipment = self.repository.get_shipment(
            matches[0]
        )

        job = shipment["job"]

        carrier = self.identify_carrier(shipment)

        direction = str(
            job.get("direction", "")
        ).lower()

        if not carrier:

            return {
                "status": "manual_review",
                "reason": "Carrier cannot be identified",
            }

        if direction not in ("import", "export"):

            return {
                "status": "manual_review",
                "reason": "Unknown shipment direction",
            }

        results = []
        missing = []

        total = Decimal("0.00")

        for container in shipment["containers"]:

            container_ref = container.get("CNTR NO")

            size = container.get("SZ")

            if direction == "import":

                start = container.get("DISCH")
                end = container.get("EMPTY RTN")

            else:

                start = container.get("GATE OUT")
                end = container.get("GATE IN")

            if not start or not end:

                missing.append({
                    "container": container_ref,
                    "reason": "Incomplete movement dates",
                })

                continue

            try:

                if str(end) > str(SCENARIO_DATE):
                    raise ValueError(
                        "Movement after scenario date"
                    )

                tariff = self.tariffs.get_tariff(
                    carrier,
                    size,
                    direction,
                    start,
                )

                calculation = calculate_dd(
                    start,
                    end,
                    tariff["free_days"],
                    tariff["tariff_bands"],
                    include_start_date=True,
                    exclude_end_date=True,
                )

                calculation["container"] = container_ref
                calculation["size"] = size
                calculation["tariff"] = tariff

                calculation["evidence"] = [
                    "LEGACY_CONTAINER_LIST.csv",
                    "REF_carrier_free_time_and_tariff.csv",
                    "TAR-01 v3, page 1",
                    "POL-01 v2, page 1",
                ]

                results.append(calculation)

                total += Decimal(
                    calculation["total_amount"]
                )

            except (ValueError, KeyError, TypeError):

                missing.append({
                    "container": container_ref,
                    "reason": (
                        "Invalid dates or unavailable tariff"
                    ),
                })

        recorded_dd = Decimal("0.00")
        recorded_storage = Decimal("0.00")

        other_currency = False

        for charge in shipment["charges"]:

            code = charge.get("CODE")

            if code not in ("DEM", "DET", "STO"):
                continue

            if charge.get("CUR") != "MYR":

                other_currency = True
                continue

            amount = Decimal(
                str(charge["AMOUNT"])
            )

            if code in ("DEM", "DET"):
                recorded_dd += amount

            elif code == "STO":
                recorded_storage += amount

        return {
            "status": (
                "calculated"
                if results and not missing
                else "partial"
                if results
                else "insufficient_evidence"
            ),
            "job_id": job["job_id"],
            "carrier_code": carrier,
            "carrier_identification": (
                "Provisional B/L prefix mapping"
            ),
            "direction": direction,
            "containers": results,
            "missing_evidence": missing,
            "calculated_dd_myr": str(
                total.quantize(Decimal("0.01"))
            ),
            "recorded_dd_myr": str(
                recorded_dd.quantize(Decimal("0.01"))
            ),
            "recorded_storage_myr": str(
                recorded_storage.quantize(Decimal("0.01"))
            ),
            "other_currency_present": other_currency,
            "charge_difference_myr": str(
                (total - recorded_dd).quantize(
                    Decimal("0.01")
                )
            ),
            "reconciliation_status": (
                "insufficient_evidence"
                if not results or missing
                else "currency_review_required"
                if other_currency
                else "amounts_match"
                if total == recorded_dd
                else "difference_requires_review"
            ),
            "responsibility": "unverified",
            "calculation_assumption": (
                "Starting date included and ending date "
                "excluded. Totals reconciled against "
                "historical billing records. Contractual "
                "ending-day treatment requires confirmation."
            ),
            "manual_review_required": True,
            "customer_reply_allowed": False,
        }


if __name__ == "__main__":

    investigator = DDInvestigator()

    counts = {}

    for job_id in investigator.repository.jobs:

        result = investigator.investigate(job_id)

        status = result["status"]

        counts[status] = counts.get(status, 0) + 1

    print("D&D investigation summary:")

    for status, count in sorted(counts.items()):

        print(f"{status}: {count}")
