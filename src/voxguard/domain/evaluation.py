"""Models representing conversation evaluation results."""

from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, Field

from voxguard.domain.violation import Severity, Violation


class EvaluationResult(BaseModel):
    """Aggregated result of evaluating a voice-agent conversation."""

    model_config = ConfigDict(extra="forbid")

    evaluation_id: str
    conversation_id: str

    evaluated_at: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    total_messages: int = Field(ge=0)
    total_events: int = Field(ge=0)

    violations: list[Violation] = Field(default_factory=list)

    risk_level: Severity = Severity.LOW
    passed: bool = True