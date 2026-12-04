"""Conversation and message domain models."""

from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class Speaker(str, Enum):
    USER = "user"
    AGENT = "agent"
    SYSTEM = "system"


class Message(BaseModel):
    """Represents one message in a conversation."""

    model_config = ConfigDict(extra="forbid")

    message_id: str
    speaker: Speaker
    content: str = Field(min_length=1)
    timestamp: datetime


class Conversation(BaseModel):
    """Represents a complete voice-agent conversation."""

    model_config = ConfigDict(extra="forbid")

    conversation_id: str
    agent_id: str
    messages: list[Message] = Field(default_factory=list)
    started_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    metadata: dict[str, Any] = Field(default_factory=dict)