import pytest
from datetime import datetime, timezone

from pydantic import ValidationError

from voxguard.domain.conversation import (
    Conversation,
    Message,
    Speaker,
)


def test_valid_message_creation():
    message = Message(
        message_id="msg-001",
        speaker=Speaker.USER,
        content="Hello",
        timestamp=datetime.now(timezone.utc),
    )

    assert message.message_id == "msg-001"
    assert message.speaker == Speaker.USER
    assert message.content == "Hello"


def test_message_rejects_empty_content():
    with pytest.raises(ValidationError):
        Message(
            message_id="msg-002",
            speaker=Speaker.USER,
            content="",
            timestamp=datetime.now(timezone.utc),
        )


def test_message_rejects_invalid_speaker():
    with pytest.raises(ValidationError):
        Message(
            message_id="msg-003",
            speaker="customer",
            content="Hello",
            timestamp=datetime.now(timezone.utc),
        )


def test_conversation_uses_independent_message_lists():
    first = Conversation(
        conversation_id="conv-001",
        agent_id="agent-001",
    )
    second = Conversation(
        conversation_id="conv-002",
        agent_id="agent-001",
    )

    first.messages.append(
        Message(
            message_id="msg-004",
            speaker=Speaker.USER,
            content="Hello",
            timestamp=datetime.now(timezone.utc),
        )
    )

    assert len(first.messages) == 1
    assert len(second.messages) == 0


def test_conversation_rejects_unexpected_fields():
    with pytest.raises(ValidationError):
        Conversation(
            conversation_id="conv-003",
            agent_id="agent-001",
            unknown_field="unexpected",
        )