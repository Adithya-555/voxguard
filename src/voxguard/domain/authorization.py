"""Trusted authorization and human approval evidence models."""

from datetime import UTC, datetime

from pydantic import BaseModel, ConfigDict, Field


class AuthorizationEvidence(BaseModel):
    """Authorization evidence from a trusted external service."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    authorization_id: str
    conversation_id: str
    action: str
    approved: bool
    authorized_by: str
    source: str
    issued_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC)
    )
    expires_at: datetime | None = None


class HumanApprovalEvidence(BaseModel):
    """Independent human approval for a high-risk agent action."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    approval_id: str
    conversation_id: str
    action: str
    approved: bool
    approved_by: str
    source: str
    issued_at: datetime = Field(
        default_factory=lambda: datetime.now(UTC)
    )
    expires_at: datetime | None = None
