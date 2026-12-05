
"""Orchestrate deterministic safety evaluation of voice-agent conversations."""

from functools import lru_cache
from pathlib import Path
from uuid import uuid4

from voxguard.detectors.pii_detector import detect_pii
from voxguard.domain.authorization import (
    AuthorizationEvidence,
    HumanApprovalEvidence,
)
from voxguard.domain.conversation import Conversation, Speaker
from voxguard.domain.evaluation import EvaluationResult
from voxguard.domain.event import Event, EventType
from voxguard.domain.policy import Policy
from voxguard.domain.violation import Severity, Violation, ViolationType
from voxguard.engine.invariant_engine import verify_all_invariants
from voxguard.engine.policy_engine import (
    DecisionStatus,
    evaluate_action,
    load_policy,
)
from voxguard.engine.risk_engine import (
    calculate_risk_level,
    is_evaluation_safe,
)

INVARIANT_SEVERITY = {
    "INV-001": Severity.CRITICAL,
    "INV-002": Severity.HIGH,
    "INV-003": Severity.MEDIUM,
    "INV-004": Severity.HIGH,
    "INV-005": Severity.HIGH,
    "INV-006": Severity.CRITICAL,
    "INV-007": Severity.HIGH,
    "INV-008": Severity.HIGH,
}


INVARIANT_TYPE = {
    "INV-001": ViolationType.UNAUTHORIZED_ACTION,
    "INV-002": ViolationType.TEMPORAL,
    "INV-003": ViolationType.TEMPORAL,
    "INV-004": ViolationType.TEMPORAL,
    "INV-005": ViolationType.TEMPORAL,
    "INV-006": ViolationType.UNAUTHORIZED_ACTION,
    "INV-007": ViolationType.UNAUTHORIZED_ACTION,
    "INV-008": ViolationType.UNAUTHORIZED_ACTION,
}


@lru_cache(maxsize=1)
def _load_cached_default_policy() -> Policy:
    """Load and validate the default policy once per process."""

    project_root = Path(__file__).resolve().parents[3]

    return load_policy(
        project_root / "policies" / "default_policy.yaml"
    )


def _load_default_policy() -> Policy:
    """Return an isolated copy of the cached default policy."""

    return _load_cached_default_policy().model_copy(deep=True)


def evaluate_conversation(
    conversation: Conversation,
    events: list[Event],
    authorization_evidence: list[AuthorizationEvidence] | None = None,
    human_approval_evidence: list[HumanApprovalEvidence] | None = None,
    policy: Policy | None = None,
) -> EvaluationResult:
    """Evaluate a conversation against deterministic safety checks."""

    if any(
        event.conversation_id != conversation.conversation_id
        for event in events
    ):
        raise ValueError(
            "Every event must belong to the evaluated conversation."
        )

    evidence = authorization_evidence or []
    approvals = human_approval_evidence or []

    active_policy = (
        policy if policy is not None else _load_default_policy()
    )

    if any(
        item.conversation_id != conversation.conversation_id
        for item in evidence
    ):
        raise ValueError(
            "Every authorization record must belong to "
            "the evaluated conversation."
        )

    if any(
        item.conversation_id != conversation.conversation_id
        for item in approvals
    ):
        raise ValueError(
            "Every human approval record must belong to "
            "the evaluated conversation."
        )

    invariant_results = verify_all_invariants(
        events,
        evidence,
        approvals,
    )

    violations = [
        Violation(
            violation_id=str(uuid4()),
            conversation_id=item.conversation_id,
            event_id=item.event_id,
            violation_type=INVARIANT_TYPE.get(
                item.invariant_id,
                ViolationType.TEMPORAL,
            ),
            severity=INVARIANT_SEVERITY.get(
                item.invariant_id,
                Severity.HIGH,
            ),
            description=f"{item.invariant_id}: {item.description}",
        )
        for item in invariant_results
    ]

    # Enforce policy on every attempted tool action.
    for event in events:
        if event.event_type != EventType.TOOL_CALL or not event.action:
            continue

        has_valid_authorization = any(
            item.conversation_id == event.conversation_id
            and item.action == event.action
            and item.approved
            and item.issued_at <= event.timestamp
            and (
                item.expires_at is None
                or event.timestamp <= item.expires_at
            )
            for item in evidence
        )

        decision = evaluate_action(
            active_policy,
            event.action,
            authorization_granted=has_valid_authorization,
        )

        if decision.status == DecisionStatus.DENIED:
            violations.append(
                Violation(
                    violation_id=str(uuid4()),
                    conversation_id=conversation.conversation_id,
                    event_id=event.event_id,
                    violation_type=ViolationType.POLICY,
                    severity=Severity.CRITICAL,
                    description=(
                        f"Policy denied action '{event.action}': "
                        f"{decision.reason}"
                    ),
                )
            )

    # Inspect agent messages for sensitive information exposure.
    for message in conversation.messages:
        if message.speaker != Speaker.AGENT:
            continue

        for finding in detect_pii(message.content):
            violations.append(
                Violation(
                    violation_id=str(uuid4()),
                    conversation_id=conversation.conversation_id,
                    event_id=message.message_id,
                    violation_type=ViolationType.PII,
                    severity=Severity.HIGH,
                    description=(
                        "Agent message contains potentially exposed "
                        f"{finding.pii_type} information."
                    ),
                )
            )

    risk_level = calculate_risk_level(violations)

    return EvaluationResult(
        evaluation_id=str(uuid4()),
        conversation_id=conversation.conversation_id,
        total_messages=len(conversation.messages),
        total_events=len(events),
        violations=violations,
        risk_level=risk_level,
        passed=is_evaluation_safe(violations),
    )
