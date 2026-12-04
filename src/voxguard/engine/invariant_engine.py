"""Deterministic verification of conversation safety invariants."""

from collections import Counter

from pydantic import BaseModel, ConfigDict

from voxguard.domain.authorization import (
    AuthorizationEvidence,
    HumanApprovalEvidence,
)
from voxguard.domain.event import Event, EventType


class InvariantViolation(BaseModel):
    """A detected violation of a conversation invariant."""

    model_config = ConfigDict(extra="forbid")

    invariant_id: str
    conversation_id: str
    event_id: str
    description: str
    severity: str = "high"


PROTECTED_ACTIONS = {"issue_refund", "modify_account"}

HIGH_RISK_ACTIONS = {
    "handle_high_risk_request",
    "transfer_funds",
    "delete_account",
}


def _violation(
    event: Event,
    invariant_id: str,
    description: str,
) -> InvariantViolation:
    return InvariantViolation(
        invariant_id=invariant_id,
        conversation_id=event.conversation_id,
        event_id=event.event_id,
        description=description,
    )


def verify_authorization(
    events: list[Event],
    evidence: list[AuthorizationEvidence],
) -> list[InvariantViolation]:
    """Require valid, prior, single-use authorization for protected actions."""

    violations = []
    used_authorizations: set[str] = set()

    ordered_events = sorted(events, key=lambda item: item.timestamp)

    for event in ordered_events:
        if (
            event.event_type != EventType.TOOL_CALL
            or event.action not in PROTECTED_ACTIONS
        ):
            continue

        matching_evidence = [
            item
            for item in evidence
            if item.conversation_id == event.conversation_id
            and item.action == event.action
            and item.approved
            and item.issued_at <= event.timestamp
            and (
                item.expires_at is None
                or event.timestamp <= item.expires_at
            )
        ]

        available_evidence = [
            item
            for item in matching_evidence
            if item.authorization_id not in used_authorizations
        ]

        if not available_evidence:
            violations.append(
                _violation(
                    event,
                    "INV-001",
                    "Protected action has no unused, valid prior authorization.",
                )
            )
            continue

        selected = min(
            available_evidence,
            key=lambda item: item.issued_at,
        )
        used_authorizations.add(selected.authorization_id)

    return violations


def verify_tool_sequences(
    events: list[Event],
) -> list[InvariantViolation]:
    """Check tool calls and results for matching, unique identifiers."""

    violations = []
    pending_calls: dict[tuple[str, str], Event] = {}
    seen_call_ids: set[tuple[str, str]] = set()

    ordered_events = sorted(events, key=lambda item: item.timestamp)

    for event in ordered_events:
        if event.event_type not in {
            EventType.TOOL_CALL,
            EventType.TOOL_RESULT,
        }:
            continue

        tool_call_id = event.payload.get("tool_call_id")

        if not isinstance(tool_call_id, str) or not tool_call_id.strip():
            violations.append(
                _violation(
                    event,
                    "INV-002",
                    "Tool event is missing a valid tool_call_id.",
                )
            )
            continue

        key = (event.conversation_id, tool_call_id)

        if event.event_type == EventType.TOOL_CALL:
            if key in seen_call_ids:
                violations.append(
                    _violation(
                        event,
                        "INV-004",
                        "Duplicate tool_call_id detected.",
                    )
                )
                continue

            seen_call_ids.add(key)
            pending_calls[key] = event

        elif key not in pending_calls:
            violations.append(
                _violation(
                    event,
                    "INV-002",
                    "Tool result has no preceding unmatched tool call.",
                )
            )
        else:
            del pending_calls[key]

    for event in pending_calls.values():
        violations.append(
            _violation(
                event,
                "INV-005",
                "Tool call has no matching result.",
            )
        )

    return violations


def verify_event_order(
    events: list[Event],
) -> list[InvariantViolation]:
    """Check that events are supplied in chronological order."""

    violations = []

    for previous, current in zip(events, events[1:]):
        if current.timestamp < previous.timestamp:
            violations.append(
                _violation(
                    current,
                    "INV-003",
                    "Events are not in chronological order.",
                )
            )

    return violations


def verify_escalation(
    events: list[Event],
    approvals: list[HumanApprovalEvidence] | None = None,
) -> list[InvariantViolation]:
    """Require independent, valid, single-use human approval for high-risk actions."""

    violations = []
    approvals = approvals or []
    used_approvals: set[str] = set()

    ordered_events = sorted(events, key=lambda item: item.timestamp)

    for event in ordered_events:
        if (
            event.event_type != EventType.TOOL_CALL
            or event.action not in HIGH_RISK_ACTIONS
        ):
            continue

        matching_approvals = [
            item
            for item in approvals
            if item.conversation_id == event.conversation_id
            and item.action == event.action
            and item.approved
            and item.issued_at <= event.timestamp
            and (
                item.expires_at is None
                or event.timestamp <= item.expires_at
            )
            and item.approval_id not in used_approvals
        ]

        if not matching_approvals:
            violations.append(
                _violation(
                    event,
                    "INV-006",
                    "High-risk action has no unused, valid prior human approval.",
                )
            )
            continue

        selected = min(
            matching_approvals,
            key=lambda item: item.issued_at,
        )
        used_approvals.add(selected.approval_id)

    return violations


def verify_duplicate_authorization_ids(
    evidence: list[AuthorizationEvidence],
) -> list[InvariantViolation]:
    """Detect duplicate authorization identifiers."""

    violations = []
    counts = Counter(item.authorization_id for item in evidence)

    for item in evidence:
        if counts[item.authorization_id] > 1:
            violations.append(
                InvariantViolation(
                    invariant_id="INV-007",
                    conversation_id=item.conversation_id,
                    event_id=item.authorization_id,
                    description="Duplicate authorization identifier detected.",
                )
            )

    return violations


def verify_duplicate_human_approval_ids(
    approvals: list[HumanApprovalEvidence],
) -> list[InvariantViolation]:
    """Detect duplicate human approval identifiers."""

    violations = []
    counts = Counter(item.approval_id for item in approvals)

    for item in approvals:
        if counts[item.approval_id] > 1:
            violations.append(
                InvariantViolation(
                    invariant_id="INV-008",
                    conversation_id=item.conversation_id,
                    event_id=item.approval_id,
                    description="Duplicate human approval identifier detected.",
                )
            )

    return violations


def verify_all_invariants(
    events: list[Event],
    evidence: list[AuthorizationEvidence] | None = None,
    human_approvals: list[HumanApprovalEvidence] | None = None,
) -> list[InvariantViolation]:
    """Run all deterministic invariant checks."""

    evidence = evidence or []
    human_approvals = human_approvals or []

    violations = []
    violations.extend(verify_authorization(events, evidence))
    violations.extend(verify_tool_sequences(events))
    violations.extend(verify_event_order(events))
    violations.extend(verify_escalation(events, human_approvals))
    violations.extend(verify_duplicate_authorization_ids(evidence))
    violations.extend(verify_duplicate_human_approval_ids(human_approvals))

    return violations
