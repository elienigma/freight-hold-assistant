import pytest

from src.services import ownership


@pytest.fixture
def shipment():

    return {
        "job": {
            "job_id": "DEMO001",
            "customer": "Demo Logistics A",
        }
    }


def test_customer_normalization():

    assert ownership.normalize_customer(
        "  DEMO   Logistics A "
    ) == "demo logistics a"


def test_verified_customer(monkeypatch, shipment):

    monkeypatch.setattr(
        ownership,
        "get_customer_link",
        lambda chat_id: "Demo Logistics A",
    )

    assert ownership.verify_ownership(
        "700100000", shipment
    ) is True


def test_wrong_customer(monkeypatch, shipment):

    monkeypatch.setattr(
        ownership,
        "get_customer_link",
        lambda chat_id: "Demo Logistics B",
    )

    assert ownership.verify_ownership(
        "700100000", shipment
    ) is False


def test_unlinked_customer(monkeypatch, shipment):

    monkeypatch.setattr(
        ownership,
        "get_customer_link",
        lambda chat_id: None,
    )

    assert ownership.verify_ownership(
        "700100000", shipment
    ) is False


def test_missing_shipment(monkeypatch):

    monkeypatch.setattr(
        ownership,
        "get_customer_link",
        lambda chat_id: "Demo Logistics A",
    )

    assert ownership.verify_ownership(
        "700100000", None
    ) is False


def test_missing_customer(monkeypatch):

    monkeypatch.setattr(
        ownership,
        "get_customer_link",
        lambda chat_id: "Demo Logistics A",
    )

    assert ownership.verify_ownership(
        "700100000", {"job": {}}
    ) is False


def test_operator_cannot_link_customer():

    with pytest.raises(PermissionError):

        ownership.link_customer(
            "700100000",
            "Demo Logistics A",
            {"id": 2, "role": "operations"},
        )


def test_supervisor_cannot_link_customer():

    with pytest.raises(PermissionError):

        ownership.link_customer(
            "700100000",
            "Demo Logistics A",
            {"id": 3, "role": "supervisor"},
        )


def test_anonymous_cannot_link_customer():

    with pytest.raises(PermissionError):

        ownership.link_customer(
            "700100000",
            "Demo Logistics A",
            None,
        )
