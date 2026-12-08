import pytest

from decimal import Decimal

from src.services.shipments import ShipmentRepository
from src.services.demurrage import calculate_dd


@pytest.fixture(scope="module")
def repository():
    return ShipmentRepository()












def test_dd_free_period():
    result = calculate_dd(
        "2026-11-01",
        "2026-11-05",
        7,
        [{"up_to": None, "daily_rate": "100"}],
    )

    assert result["chargeable_days"] == 0
    assert Decimal(result["total_amount"]) == 0


def test_dd_tiered_tariff():
    result = calculate_dd(
        "2026-11-01",
        "2026-11-15",
        7,
        [
            {"up_to": 3, "daily_rate": "100"},
            {"up_to": None, "daily_rate": "150"},
        ],
    )

    assert result["chargeable_days"] == 7
    assert Decimal(result["total_amount"]) == 900
    assert len(result["breakdown"]) == 7


def test_dd_invalid_dates():
    with pytest.raises(ValueError):
        calculate_dd(
            "2026-11-15",
            "2026-11-01",
            7,
            [],
        )


def test_dd_missing_tariff():
    with pytest.raises(ValueError):
        calculate_dd(
            "2026-11-01",
            "2026-11-15",
            7,
            [],
        )


def test_dd_negative_rate():
    with pytest.raises(ValueError):
        calculate_dd(
            "2026-11-01",
            "2026-11-15",
            7,
            [{"up_to": None, "daily_rate": "-100"}],
        )
