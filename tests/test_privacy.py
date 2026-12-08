import pytest

from src.privacy.gateway import PrivacyGateway


def test_email_masking():
    gateway = PrivacyGateway()
    result = gateway.prepare_for_ai(
        "Contact test@example.com"
    )
    assert "test@example.com" not in result
    assert "[EMAIL]" in result


def test_nric_masking():
    gateway = PrivacyGateway()
    result = gateway.prepare_for_ai(
        "NRIC: 990101-14-1234"
    )
    assert "990101-14-1234" not in result
    assert "[NRIC]" in result


def test_phone_masking():
    gateway = PrivacyGateway()
    result = gateway.prepare_for_ai(
        "Call +60123456789"
    )
    assert "+60123456789" not in result
    assert "[PHONE]" in result


def test_known_person_masking():
    gateway = PrivacyGateway(
        known_entities=["Sample Person"]
    )
    result = gateway.prepare_for_ai(
        "Sample Person requested delivery."
    )
    assert "Sample Person" not in result


def test_structured_record():
    gateway = PrivacyGateway()

    result = gateway.mask_record({
        "name": "Sample Person",
        "email": "test@example.com",
        "chat_id": 123456789,
        "status": "HLD",
    })

    assert result["name"] == "[REDACTED]"
    assert result["email"] == "[REDACTED]"
    assert result["chat_id"] == "[REDACTED]"
    assert result["status"] == "HLD"


def test_ocr_text():
    gateway = PrivacyGateway()

    result = gateway.prepare_for_ai(
        "Scanned document\n"
        "NRIC: 990101141234\n"
        "Email: test@example.com"
    )

    assert "990101141234" not in result
    assert "test@example.com" not in result


def test_reject_raw_image_bytes():
    gateway = PrivacyGateway()

    with pytest.raises(TypeError):
        gateway.prepare_for_ai(b"raw-image-data")


def test_detect_unmasked_data():
    gateway = PrivacyGateway()
    assert not gateway.validate("test@example.com")


def test_preserve_shipment_reference():
    gateway = PrivacyGateway()

    text = "Container ABCU1234567 is held."
    assert gateway.prepare_for_ai(text) == text
