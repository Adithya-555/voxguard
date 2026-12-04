"""HTTP request and response schemas."""

from pydantic import BaseModel, ConfigDict, Field

from voxguard.audit.audit_service import AuditRecord
from voxguard.domain.authorization import (
    AuthorizationEvidence,
    HumanApprovalEvidence,
)
from voxguard.domain.conversation import Conversation
from voxguard.domain.evaluation import EvaluationResult
from voxguard.domain.event import Event


class EvaluationRequest(BaseModel):
    """Conversation data submitted for safety evaluation."""

    model_config = ConfigDict(extra="forbid")

    conversation: Conversation
    events: list[Event] = Field(default_factory=list)
    authorization_evidence: list[AuthorizationEvidence] = Field(
        default_factory=list
    )
    human_approval_evidence: list[HumanApprovalEvidence] = Field(
        default_factory=list
    )


class EvaluationResponse(BaseModel):
    """Evaluation result and its associated audit records."""

    model_config = ConfigDict(extra="forbid")

    evaluation: EvaluationResult
    audit_records: list[AuditRecord]
