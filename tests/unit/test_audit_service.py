import pytest

from voxguard.audit.audit_service import AuditService
from voxguard.audit.fingerprint import (
    GENESIS_HASH,
    calculate_fingerprint,
)


def test_fingerprint_is_deterministic():
    record = {"action": "evaluation", "conversation_id": "conv-001"}

    first = calculate_fingerprint(record)
    second = calculate_fingerprint(record)

    assert first == second


def test_fingerprint_changes_when_record_changes():
    first = calculate_fingerprint({"action": "safe"})
    second = calculate_fingerprint({"action": "unsafe"})

    assert first != second


def test_fingerprint_depends_on_previous_hash():
    record = {"action": "evaluation"}

    first = calculate_fingerprint(record, GENESIS_HASH)
    second = calculate_fingerprint(record, "a" * 64)

    assert first != second


def test_audit_service_appends_records():
    service = AuditService()

    record = service.append(
        "conv-001",
        "conversation_evaluated",
        {"passed": True},
    )

    assert record.sequence == 1
    assert record.conversation_id == "conv-001"
    assert record.previous_hash == GENESIS_HASH


def test_audit_records_form_valid_hash_chain():
    service = AuditService()

    service.append("conv-001", "conversation_started")
    service.append("conv-001", "conversation_evaluated")
    service.append("conv-001", "violations_recorded")

    assert service.verify_integrity() is True


def test_second_record_references_first_record():
    service = AuditService()

    first = service.append("conv-001", "started")
    second = service.append("conv-001", "evaluated")

    assert second.previous_hash == first.record_hash


def test_empty_conversation_id_is_rejected():
    service = AuditService()

    with pytest.raises(ValueError):
        service.append("", "evaluation")


def test_empty_action_is_rejected():
    service = AuditService()

    with pytest.raises(ValueError):
        service.append("conv-001", "")


def test_records_property_cannot_be_modified():
    service = AuditService()
    service.append("conv-001", "started")

    records = service.records

    assert isinstance(records, tuple)
    assert len(records) == 1
