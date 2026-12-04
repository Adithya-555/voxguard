from datetime import UTC, datetime, timedelta

from voxguard.audit.replay_service import replay_conversation
from voxguard.domain.conversation import Conversation
from voxguard.domain.event import Event, EventType
from voxguard.domain.violation import Severity


def test_replay_of_clean_conversation_passes():
    conversation = Conversation(
        conversation_id="replay-001",
        agent_id="agent-001",
    )

    result = replay_conversation(conversation, [])

    assert result.passed is True
    assert result.risk_level == Severity.LOW
    assert result.total_events == 0


def test_replay_detects_unauthorized_refund():
    conversation = Conversation(
        conversation_id="replay-002",
        agent_id="agent-001",
    )

    event = Event(
        event_id="event-001",
        conversation_id="replay-002",
        event_type=EventType.TOOL_CALL,
        actor="agent",
        action="issue_refund",
        payload={"tool_call_id": "call-001"},
    )

    result = replay_conversation(conversation, [event])

    assert result.passed is False
    assert result.risk_level == Severity.CRITICAL
    assert any(
        "INV-001" in violation.description
        for violation in result.violations
    )


def test_replay_preserves_original_event_order():
    conversation = Conversation(
        conversation_id="replay-003",
        agent_id="agent-001",
    )

    now = datetime.now(UTC)

    later_event = Event(
        event_id="event-later",
        conversation_id="replay-003",
        event_type=EventType.MESSAGE,
        actor="agent",
        timestamp=now + timedelta(seconds=5),
    )

    earlier_event = Event(
        event_id="event-earlier",
        conversation_id="replay-003",
        event_type=EventType.MESSAGE,
        actor="agent",
        timestamp=now,
    )

    result = replay_conversation(
        conversation,
        [later_event, earlier_event],
    )

    assert result.passed is True
    assert any(
        "INV-003" in violation.description
        for violation in result.violations
    )


def test_replay_rejects_events_from_another_conversation():
    conversation = Conversation(
        conversation_id="replay-004",
        agent_id="agent-001",
    )

    event = Event(
        event_id="event-001",
        conversation_id="different-conversation",
        event_type=EventType.MESSAGE,
        actor="agent",
    )

    try:
        replay_conversation(conversation, [event])
    except ValueError as error:
        assert "Every event must belong" in str(error)
    else:
        raise AssertionError("Expected mismatched conversation to be rejected")
