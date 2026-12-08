from datetime import date, timedelta
from decimal import Decimal


def calculate_dd(
    start_date,
    end_date,
    free_days,
    tariff_bands,
    include_start_date=False,
    exclude_end_date=False,
):
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)

    if end < start:
        raise ValueError(
            "End date cannot precede start date"
        )

    if not isinstance(free_days, int) or free_days < 0:
        raise ValueError("Invalid free days")

    bands = []
    previous_limit = 0

    for band in tariff_bands:
        limit = band["up_to"]
        rate = Decimal(str(band["daily_rate"]))

        if not rate.is_finite() or rate < 0:
            raise ValueError("Invalid tariff rate")

        if previous_limit is None:
            raise ValueError(
                "Unlimited tariff must be last"
            )

        if limit is not None:
            if not isinstance(limit, int):
                raise ValueError("Invalid tariff limit")

            if limit <= previous_limit:
                raise ValueError(
                    "Tariff limits must increase"
                )

        bands.append((limit, rate))
        previous_limit = limit

    elapsed_days = max(
        0,
        (end - start).days
        + int(include_start_date)
        - int(exclude_end_date),
    )

    chargeable_days = max(
        0,
        elapsed_days - free_days,
    )

    breakdown = []
    total = Decimal("0.00")

    for day in range(1, chargeable_days + 1):

        daily_rate = None

        for limit, rate in bands:
            if limit is None or day <= limit:
                daily_rate = rate
                break

        if daily_rate is None:
            raise ValueError(
                "Incomplete tariff coverage"
            )

        charge_date = start + timedelta(
            days=free_days + day
            - int(include_start_date)
        )

        total += daily_rate

        breakdown.append({
            "chargeable_day": day,
            "date": charge_date.isoformat(),
            "rate": str(daily_rate),
            "cause": "unverified",
            "responsible_party": "unverified",
        })

    return {
        "start_date": start_date,
        "end_date": end_date,
        "elapsed_days": elapsed_days,
        "free_days": free_days,
        "chargeable_days": chargeable_days,
        "total_amount": str(total),
        "breakdown": breakdown,
        "day_count_convention": (
            ("include_start" if include_start_date
            else "exclude_start")
            + "_and_"
            + ("exclude_end" if exclude_end_date
                else "include_end")
        ),
    }


if __name__ == "__main__":

    result = calculate_dd(
        start_date="2026-11-01",
        end_date="2026-11-15",
        free_days=7,
        tariff_bands=[
            {"up_to": 3, "daily_rate": "100.00"},
            {"up_to": None, "daily_rate": "150.00"},
        ],
    )

    print("=" * 45)
    print("SYNTHETIC D&D CALCULATION")
    print("=" * 45)

    print("Elapsed days:", result["elapsed_days"])
    print("Free days:", result["free_days"])

    print(
        "Chargeable days:",
        result["chargeable_days"],
    )

    print(
        "Total amount: RM",
        result["total_amount"],
    )
