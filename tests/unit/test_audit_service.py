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

def test_concurrent_appends_preserve_sequence_and_integrity():
    from concurrent.futures import ThreadPoolExecutor

    service = AuditService()
    total_writes = 2000

    def append_record(index):
        return service.append(
            f"conversation-{index}",
            "concurrent_write",
            {"index": index},
        )

    with ThreadPoolExecutor(max_workers=16) as executor:
        records = list(executor.map(append_record, range(total_writes)))

    snapshot = service.records

    assert len(snapshot) == total_writes
    assert sorted(record.sequence for record in records) == list(
        range(1, total_writes + 1)
    )
    assert [record.sequence for record in snapshot] == list(
        range(1, total_writes + 1)
    )
    assert service.verify_integrity()


def test_mutating_input_and_returned_records_does_not_break_integrity():
    service = AuditService()
    details = {"nested": {"value": 1}}

    record = service.append(
        "test-conversation",
        "test",
        details,
    )

    details["nested"]["value"] = 2
    assert service.verify_integrity()

    record.details["nested"]["value"] = 3
    assert service.verify_integrity()

    snapshot = service.records
    snapshot[0].details["nested"]["value"] = 4

    assert service.records[0].details["nested"]["value"] == 1
    assert service.verify_integrity()
