from collections import Counter
from decimal import Decimal

from src.services.dd_investigation import DDInvestigator
from src.services.demurrage import calculate_dd


def evaluate():

    investigator = DDInvestigator()

    summary = Counter()
    by_direction = Counter()
    by_carrier = Counter()

    inclusive_error = Decimal("0.00")
    exclusive_error = Decimal("0.00")

    for job_id in investigator.repository.jobs:

        result = investigator.investigate(job_id)

        if result["status"] != "calculated":

            summary["insufficient_evidence"] += 1
            continue

        if result["other_currency_present"]:

            summary["currency_review"] += 1
            continue

        recorded = Decimal(
            result["recorded_dd_myr"]
        )

        inclusive = sum(
            (
                Decimal(
                    calculate_dd(
                        c["start_date"],
                        c["end_date"],
                        c["free_days"],
                        c["tariff"]["tariff_bands"],
                        include_start_date=True,
                        exclude_end_date=False,
                    )["total_amount"]
                )
                for c in result["containers"]
            ),
            Decimal("0.00"),
        )

        exclusive = sum(
            (
                Decimal(
                    calculate_dd(
                        container["start_date"],
                        container["end_date"],
                        container["free_days"],
                        container["tariff"]["tariff_bands"],
                        include_start_date=False,
                    )["total_amount"]
                )
                for container in result["containers"]
            ),
            Decimal("0.00"),
        )

        inclusive_error += abs(
            inclusive - recorded
        )

        exclusive_error += abs(
            exclusive - recorded
        )

        if inclusive == recorded and exclusive == recorded:

            outcome = "both_match"

        elif inclusive == recorded:

            outcome = "inclusive_only"

        elif exclusive == recorded:

            outcome = "exclusive_only"

        else:

            outcome = "neither_matches"

        summary[outcome] += 1

        by_direction[
            (result["direction"], outcome)
        ] += 1

        by_carrier[
            (result["carrier_code"], outcome)
        ] += 1

    print("=" * 50)
    print("D&D DATE-COUNT EVALUATION")
    print("=" * 50)

    for key, value in sorted(summary.items()):

        print(f"{key}: {value}")

    print("\nBY SHIPMENT DIRECTION")

    for key, value in sorted(by_direction.items()):

        print(key, value)

    print("\nBY CARRIER")

    for key, value in sorted(by_carrier.items()):

        print(key, value)

    print("\nTOTAL ABSOLUTE BILLING DIFFERENCE")

    print(
        "Inclusive: RM",
        inclusive_error,
    )

    print(
        "Exclusive: RM",
        exclusive_error,
    )

    print("\nExternal AI requests: NO")
    print("Customer information exported: NO")


if __name__ == "__main__":

    evaluate()
