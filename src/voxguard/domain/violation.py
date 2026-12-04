"""Models for recording detected safety violations."""

from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class Severity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class ViolationType(str, Enum):
    POLICY = "policy_violation"
    PII = "pii_exposure"
    UNAUTHORIZED_ACTION = "unauthorized_action"
    TEMPORAL = "temporal_violation"
    UNSUPPORTED_CLAIM = "unsupported_claim"


class Violation(BaseModel):
    """Represents a safety violation detected by VoxGuard."""

    model_config = ConfigDict(extra="forbid")

    violation_id: str
    conversation_id: str
    event_id: str | None = None
    violation_type: ViolationType
    severity: Severity
    description: str
    detected_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    resolved: bool = False