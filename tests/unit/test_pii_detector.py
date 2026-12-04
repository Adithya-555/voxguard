import pytest

from voxguard.detectors.pii_detector import detect_pii


def test_detects_email_address():
    findings = detect_pii("Contact user@example.com for help.")

    assert len(findings) == 1
    assert findings[0].pii_type == "email"
    assert findings[0].matched_value == "user@example.com"


def test_detects_indian_phone_number():
    findings = detect_pii("Call me at +91 98765 43210.")

    assert any(item.pii_type == "phone" for item in findings)


def test_detects_valid_credit_card_number():
    findings = detect_pii("Card number: 4111 1111 1111 1111")

    assert any(item.pii_type == "credit_card" for item in findings)


def test_rejects_invalid_credit_card_checksum():
    findings = detect_pii("Card number: 4111 1111 1111 1112")

    assert not any(item.pii_type == "credit_card" for item in findings)


def test_detects_multiple_pii_types():
    text = "Email: user@example.com, phone: +91 98765 43210"
    findings = detect_pii(text)

    detected_types = {item.pii_type for item in findings}

    assert "email" in detected_types
    assert "phone" in detected_types


def test_returns_empty_list_when_no_pii_exists():
    assert detect_pii("Hello, how can I help you today?") == []


def test_finding_contains_correct_text_positions():
    text = "Email: user@example.com"
    finding = detect_pii(text)[0]

    assert text[finding.start:finding.end] == finding.matched_value


def test_rejects_non_string_input():
    with pytest.raises(TypeError):
        detect_pii(None)
