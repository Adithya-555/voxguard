
import pytest

from voxguard.audit.audit_service import AuditService
from voxguard.domain.conversation import Conversation
from voxguard.domain.event import Event, EventType
from voxguard.domain.violation import Severity
from voxguard.workers.processor import process_conversation


def test_clean_conversation_is_evaluated_and_audited():
    conversation = Conversation(
        conversation_id="process-001",
        agent_id="agent-001",
    )
    audit_service = AuditService()

    result = process_conversation(
        conversation=conversation,
        events=[],
        audit_service=audit_service,
    )

    assert result.passed is True
    assert len(audit_service.records) == 2
    assert audit_service.records[0].action == "evaluation_started"
    assert audit_service.records[-1].action == "evaluation_completed"
    assert audit_service.verify_integrity() is True


def test_unauthorized_action_is_recorded_in_audit_trail():
    conversation = Conversation(
        conversation_id="process-002",
        agent_id="agent-001",
    )
    event = Event(
        event_id="event-001",
        conversation_id="process-002",
        event_type=EventType.TOOL_CALL,
        actor="agent",
        action="issue_refund",
        payload={"tool_call_id": "call-001"},
    )
    audit_service = AuditService()

    result = process_conversation(
        conversation=conversation,
        events=[event],
        audit_service=audit_service,
    )

    assert result.passed is False
    assert result.risk_level == Severity.CRITICAL
    assert audit_service.records[0].action == "evaluation_started"
    assert audit_service.records[-1].action == "evaluation_completed"
    assert any(
        record.action == "violation_detected"
        for record in audit_service.records[1:-1]
    )
    assert audit_service.verify_integrity() is True


def test_failed_evaluation_is_recorded_and_exception_is_raised():
    conversation = Conversation(
        conversation_id="process-003",
        agent_id="agent-001",
    )
    event = Event(
        event_id="event-001",
        conversation_id="another-conversation",
        event_type=EventType.MESSAGE,
        actor="agent",
    )
    audit_service = AuditService()

    with pytest.raises(ValueError):
        process_conversation(
            conversation=conversation,
            events=[event],
            audit_service=audit_service,
        )

    assert audit_service.records[-1].action == "evaluation_failed"
    assert audit_service.records[-1].details["error_type"] == "ValueError"
    assert audit_service.verify_integrity() is True
