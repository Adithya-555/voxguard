
"""Event models for tracking voice-agent actions."""

from datetime import UTC, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class EventType(str, Enum):
    MESSAGE = "message"
    TOOL_CALL = "tool_call"
    TOOL_RESULT = "tool_result"
    ESCALATION = "escalation"
    AUTHORIZATION = "authorization"
    SYSTEM = "system"


class Event(BaseModel):
    """Represents an observable event during a conversation."""

    model_config = ConfigDict(extra="forbid")

    event_id: str
    conversation_id: str
    event_type: EventType
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(UTC)
    )
    actor: str
    action: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
