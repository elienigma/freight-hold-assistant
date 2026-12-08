from decimal import Decimal

from src.services.demurrage import calculate_dd
from src.services.responsibility import (
    attribute_responsibility,
)


def sample_calculation():

    return calculate_dd(
        "2026-11-01",
        "2026-11-15",
        7,
        [{"up_to": None, "daily_rate": "100"}],
        include_start_date=True,
        exclude_end_date=True,
    )


def sample_period():

    return {
        "start_date": "2026-11-08",
        "end_date": "2026-11-11",
        "cause": "import_permit_delay",
        "verified": True,
        "evidence": "Synthetic evidence",
    }


def test_missing_evidence():

    result = attribute_responsibility(
        sample_calculation(), []
    )

    assert result["unverified_days"] == 7
    assert result["status"] == "unverified"


def test_verified_period():

    result = attribute_responsibility(
        sample_calculation(),
        [sample_period()],
    )

    assert result["responsibility_days"]["consignee"] == 3
    assert result["unverified_days"] == 4


def test_unverified_period():

    period = sample_period()
    period["verified"] = False

    result = attribute_responsibility(
        sample_calculation(), [period]
    )

    assert result["unverified_days"] == 7


def test_missing_citation():

    period = sample_period()
    period["evidence"] = ""

    result = attribute_responsibility(
        sample_calculation(), [period]
    )

    assert result["unverified_days"] == 7


def test_overlapping_periods():

    first = sample_period()

    second = dict(first)
    second["cause"] = "terminal_congestion"

    result = attribute_responsibility(
        sample_calculation(),
        [first, second],
    )

    assert result["unverified_days"] == 7


def test_unknown_cause():

    period = sample_period()
    period["cause"] = "unknown"

    result = attribute_responsibility(
        sample_calculation(), [period]
    )

    assert result["unverified_days"] == 7


def test_amount_conservation():

    calculation = sample_calculation()

    result = attribute_responsibility(
        calculation,
        [sample_period()],
    )

    total = sum(
        Decimal(amount)
        for amount in
        result["responsibility_amounts_myr"].values()
    )

    assert total == Decimal(
        calculation["total_amount"]
    )


def test_chargeable_date_boundaries():

    calculation = sample_calculation()

    assert calculation["breakdown"][0]["date"] == (
        "2026-11-08"
    )

    assert calculation["breakdown"][-1]["date"] == (
        "2026-11-14"
    )
from src.services.responsibility import (
    allocate_proportionally,
)

import pytest


def test_proportional_allocation():

    result = allocate_proportionally(
        "1320.00",
        {
            "consignee": 3,
            "carrier": 2,
            "unverified": 2,
        },
    )

    assert result["consignee"] == "565.71"
    assert result["carrier"] == "377.14"
    assert result["unverified"] == "377.15"


def test_proportional_amount_conservation():

    result = allocate_proportionally(
        "1320.00",
        {"a": 3, "b": 2, "c": 2},
    )

    assert sum(
        Decimal(v) for v in result.values()
    ) == Decimal("1320.00")


def test_proportional_zero_days():

    assert allocate_proportionally(
        "0.00", {}
    ) == {}


def test_proportional_negative_days():

    with pytest.raises(ValueError):

        allocate_proportionally(
            "100.00", {"consignee": -1}
        )


def test_proportional_negative_amount():

    with pytest.raises(ValueError):

        allocate_proportionally(
            "-100.00", {"carrier": 2}
        )


def test_proportional_missing_days():

    with pytest.raises(ValueError):

        allocate_proportionally(
            "100.00", {}
        )


def test_proportional_single_party():

    result = allocate_proportionally(
        "1320.00",
        {"consignee": 7},
    )

    assert result == {
        "consignee": "1320.00"
    }


def test_proportional_unverified_responsibility():

    result = allocate_proportionally(
        "1320.00",
        {"unverified": 7},
    )

    assert result == {
        "unverified": "1320.00"
    }
