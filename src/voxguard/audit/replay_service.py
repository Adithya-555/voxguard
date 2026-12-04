"""Conversation replay and re-evaluation service."""

from voxguard.domain.authorization import (
    AuthorizationEvidence,
    HumanApprovalEvidence,
)
from voxguard.domain.conversation import Conversation
from voxguard.domain.evaluation import EvaluationResult
from voxguard.domain.event import Event
from voxguard.domain.policy import Policy
from voxguard.engine.evaluator import evaluate_conversation


def replay_conversation(
    conversation: Conversation,
    events: list[Event],
    authorization_evidence: list[AuthorizationEvidence] | None = None,
    human_approval_evidence: list[HumanApprovalEvidence] | None = None,
    policy: Policy | None = None,
) -> EvaluationResult:
    """Re-evaluate recorded inputs without changing their original order."""

    return evaluate_conversation(
        conversation=conversation,
        events=events,
        authorization_evidence=authorization_evidence,
        human_approval_evidence=human_approval_evidence,
        policy=policy,
    )
