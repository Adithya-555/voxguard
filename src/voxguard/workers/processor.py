
"""Orchestrate conversation evaluation and audit recording."""

from voxguard.audit.audit_service import AuditService
from voxguard.domain.authorization import (
    AuthorizationEvidence,
    HumanApprovalEvidence,
)
from voxguard.domain.conversation import Conversation
from voxguard.domain.evaluation import EvaluationResult
from voxguard.domain.event import Event
from voxguard.domain.policy import Policy
from voxguard.engine.evaluator import evaluate_conversation


def process_conversation(
    conversation: Conversation,
    events: list[Event],
    audit_service: AuditService,
    authorization_evidence: list[AuthorizationEvidence] | None = None,
    human_approval_evidence: list[HumanApprovalEvidence] | None = None,
    policy: Policy | None = None,
) -> EvaluationResult:
    """Evaluate a conversation and record its outcome in the audit trail."""

    conversation_id = conversation.conversation_id

    audit_service.append(
        conversation_id=conversation_id,
        action="evaluation_started",
        details={
            "message_count": len(conversation.messages),
            "event_count": len(events),
        },
    )

    try:
        result = evaluate_conversation(
            conversation=conversation,
            events=events,
            authorization_evidence=authorization_evidence,
            human_approval_evidence=human_approval_evidence,
            policy=policy,
        )
    except Exception as exc:
        audit_service.append(
            conversation_id=conversation_id,
            action="evaluation_failed",
            details={"error_type": type(exc).__name__},
        )
        raise

    for violation in result.violations:
        audit_service.append(
            conversation_id=conversation_id,
            action="violation_detected",
            details={
                "violation_id": violation.violation_id,
                "violation_type": violation.violation_type.value,
                "severity": violation.severity.value,
                "event_id": violation.event_id,
            },
        )

    audit_service.append(
        conversation_id=conversation_id,
        action="evaluation_completed",
        details={
            "evaluation_id": result.evaluation_id,
            "passed": result.passed,
            "risk_level": result.risk_level.value,
            "violation_count": len(result.violations),
        },
    )

    return result
