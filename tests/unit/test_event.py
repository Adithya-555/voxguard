from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from voxguard.domain.event import Event, EventType


def test_valid_tool_call_event():
    event = Event(
        event_id="evt-001",
        conversation_id="conv-001",
        event_type=EventType.TOOL_CALL,
        actor="voice_agent",
        action="transfer_money",
        payload={"amount": 5000, "currency": "INR"},
    )

    assert event.event_id == "evt-001"
    assert event.event_type == EventType.TOOL_CALL
    assert event.action == "transfer_money"
    assert event.payload["amount"] == 5000


def test_event_generates_timestamp_by_default():
    event = Event(
        event_id="evt-002",
        conversation_id="conv-001",
        event_type=EventType.MESSAGE,
        actor="user",
    )

    assert isinstance(event.timestamp, datetime)
    assert event.timestamp.tzinfo == timezone.utc


def test_event_rejects_invalid_event_type():
    with pytest.raises(ValidationError):
        Event(
            event_id="evt-003",
            conversation_id="conv-001",
            event_type="unknown_event",
            actor="user",
        )


def test_event_uses_independent_payload_dictionaries():
    first = Event(
        event_id="evt-004",
        conversation_id="conv-001",
        event_type=EventType.SYSTEM,
        actor="system",
    )

    second = Event(
        event_id="evt-005",
        conversation_id="conv-001",
        event_type=EventType.SYSTEM,
        actor="system",
    )

    first.payload["status"] = "processed"

    assert first.payload != second.payload
    assert second.payload == {}


def test_event_rejects_unexpected_fields():
    with pytest.raises(ValidationError):
        Event(
            event_id="evt-006",
            conversation_id="conv-001",
            event_type=EventType.MESSAGE,
            actor="user",
            unexpected_field="invalid",
        )