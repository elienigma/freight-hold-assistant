import pytest

from src.services import real_demo_guard as guard
from src.services.isolated_demo_repository import (
    IsolatedDemoRepository,
)
from src.retrieval.demo_engine import DemoRetrievalEngine
from src.privacy.gateway import PrivacyGateway


@pytest.fixture
def demo_config(monkeypatch):

    monkeypatch.setenv("TELEGRAM_MODE", "real_demo")
    monkeypatch.setenv("DEMO_MODE", "1")
    monkeypatch.setenv(
        "TELEGRAM_API_BASE",
        "https://api.telegram.org",
    )
    monkeypatch.setenv(
        "TELEGRAM_BOT_TOKEN",
        "synthetic-test-token",
    )
    monkeypatch.setenv(
        "DEMO_ALLOWED_CHAT_ID",
        "123456789",
    )
    monkeypatch.setattr(
        guard,
        "DATABASE_PATH",
        guard.ROOT_DIR / "data" / "telegram_demo.db",
    )


def test_valid_demo_configuration(demo_config):
    assert guard.validate_real_demo() is True


def test_unauthorized_chat(demo_config):
    assert not guard.allowed_chat("987654321")


def test_authorized_chat(demo_config):
    assert guard.allowed_chat("123456789")


def test_missing_allowlist(demo_config, monkeypatch):
    monkeypatch.delenv("DEMO_ALLOWED_CHAT_ID")

    with pytest.raises(RuntimeError):
        guard.validate_real_demo()


def test_unsafe_database(demo_config, monkeypatch):
    monkeypatch.setattr(
        guard,
        "DATABASE_PATH",
        guard.ROOT_DIR / "data" / "freight.db",
    )

    with pytest.raises(RuntimeError):
        guard.validate_real_demo()


def test_invalid_api(demo_config, monkeypatch):
    monkeypatch.setenv(
        "TELEGRAM_API_BASE",
        "http://127.0.0.1:8082",
    )

    with pytest.raises(RuntimeError):
        guard.validate_real_demo()


def test_demo_mode_required(demo_config, monkeypatch):
    monkeypatch.setenv("DEMO_MODE", "0")

    with pytest.raises(RuntimeError):
        guard.validate_real_demo()


def test_simulator_token_rejected(
    demo_config, monkeypatch
):
    monkeypatch.setenv(
        "TELEGRAM_BOT_TOKEN",
        "simulator-token",
    )

    with pytest.raises(RuntimeError):
        guard.validate_real_demo()


def test_repository_contains_only_synthetic_job():
    repository = IsolatedDemoRepository()

    assert list(repository.jobs) == ["IM999999"]


def test_unknown_shipment_unavailable():
    repository = IsolatedDemoRepository()

    assert repository.get_shipment("IM000001") is None


def test_unknown_reference_unavailable():
    repository = IsolatedDemoRepository()

    assert repository.find_jobs("UNKNOWN") == []


def test_repository_returns_independent_records():
    repository = IsolatedDemoRepository()

    shipment = repository.get_shipment("IM999999")
    shipment["job"]["customer"] = "Changed"

    original = repository.get_shipment("IM999999")

    assert original["job"]["customer"] == "Demo Logistics A"


def test_synthetic_procedure_only():
    result = DemoRetrievalEngine().search(
        "Shipment clearance"
    )

    assert result["status"] == "found"
    assert len(result["results"]) == 1

    assert result["results"][0]["citation"].startswith(
        "DEMO-SOP-01"
    )


def test_email_masking():
    gateway = PrivacyGateway()
    value = "synthetic.person@example.test"

    assert value not in gateway.prepare_for_ai(value)


def test_known_entity_masking():
    gateway = PrivacyGateway(
        known_entities=["Synthetic Test Person"]
    )

    result = gateway.prepare_for_ai(
        "Contact Synthetic Test Person"
    )

    assert "Synthetic Test Person" not in result


def test_raw_image_bytes_rejected():
    gateway = PrivacyGateway()

    with pytest.raises(TypeError):
        gateway.prepare_for_ai(b"synthetic image bytes")
