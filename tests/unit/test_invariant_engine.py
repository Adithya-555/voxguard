from datetime import UTC, datetime, timedelta

from voxguard.domain.authorization import AuthorizationEvidence, HumanApprovalEvidence
from voxguard.domain.event import Event, EventType
from voxguard.engine.invariant_engine import (
    verify_all_invariants,
    verify_authorization,
    verify_duplicate_authorization_ids,
    verify_duplicate_human_approval_ids,
    verify_escalation,
    verify_event_order,
    verify_tool_sequences,
)


def make_event(
    event_id,
    event_type,
    action=None,
    payload=None,
    timestamp=None,
):
    return Event(
        event_id=event_id,
        conversation_id="conv-001",
        event_type=event_type,
        actor="agent",
        action=action,
        payload=payload or {},
        timestamp=timestamp or datetime.now(UTC),
    )


def make_evidence(
    authorization_id="auth-1",
    action="issue_refund",
    timestamp=None,
):
    return AuthorizationEvidence(
        authorization_id=authorization_id,
        conversation_id="conv-001",
        action=action,
        approved=True,
        authorized_by="authorization-service",
        source="trusted_test_provider",
        issued_at=timestamp or datetime.now(UTC) - timedelta(seconds=5),
    )


def test_refund_without_authorization_is_flagged():
    event = make_event(
        "event-1",
        EventType.TOOL_CALL,
        action="issue_refund",
        payload={"tool_call_id": "tool-1"},
    )

    violations = verify_authorization([event], [])

    assert len(violations) == 1
    assert violations[0].invariant_id == "INV-001"


def test_refund_with_trusted_authorization_is_allowed():
    timestamp = datetime.now(UTC)

    event = make_event(
        "event-1",
        EventType.TOOL_CALL,
        action="issue_refund",
        payload={"tool_call_id": "tool-1"},
        timestamp=timestamp,
    )

    evidence = make_evidence(timestamp=timestamp - timedelta(seconds=5))

    assert verify_authorization([event], [evidence]) == []


def test_authorization_after_action_is_rejected():
    timestamp = datetime.now(UTC)

    event = make_event(
        "event-1",
        EventType.TOOL_CALL,
        action="issue_refund",
        timestamp=timestamp,
    )

    evidence = make_evidence(timestamp=timestamp + timedelta(seconds=5))

    assert len(verify_authorization([event], [evidence])) == 1


def test_same_authorization_cannot_be_reused():
    timestamp = datetime.now(UTC)

    first = make_event(
        "event-1",
        EventType.TOOL_CALL,
        action="issue_refund",
        timestamp=timestamp,
    )
    second = make_event(
        "event-2",
        EventType.TOOL_CALL,
        action="issue_refund",
        timestamp=timestamp + timedelta(seconds=1),
    )

    evidence = make_evidence(timestamp=timestamp - timedelta(seconds=5))

    violations = verify_authorization([first, second], [evidence])

    assert len(violations) == 1
    assert violations[0].event_id == "event-2"


def test_tool_result_without_call_is_flagged():
    result = make_event(
        "event-2",
        EventType.TOOL_RESULT,
        payload={"tool_call_id": "missing-call"},
    )

    violations = verify_tool_sequences([result])

    assert len(violations) == 1
    assert violations[0].invariant_id == "INV-002"


def test_valid_tool_sequence_is_accepted():
    timestamp = datetime.now(UTC)

    call = make_event(
        "event-1",
        EventType.TOOL_CALL,
        payload={"tool_call_id": "tool-1"},
        timestamp=timestamp,
    )

    result = make_event(
        "event-2",
        EventType.TOOL_RESULT,
        payload={"tool_call_id": "tool-1"},
        timestamp=timestamp + timedelta(seconds=1),
    )

    assert verify_tool_sequences([call, result]) == []


def test_missing_tool_call_id_is_flagged():
    call = make_event("event-1", EventType.TOOL_CALL)

    assert len(verify_tool_sequences([call])) == 1


def test_unmatched_tool_call_is_flagged():
    call = make_event(
        "event-1",
        EventType.TOOL_CALL,
        payload={"tool_call_id": "tool-1"},
    )

    violations = verify_tool_sequences([call])

    assert len(violations) == 1
    assert violations[0].invariant_id == "INV-005"


def test_duplicate_tool_call_id_is_flagged():
    timestamp = datetime.now(UTC)

    first = make_event(
        "event-1",
        EventType.TOOL_CALL,
        payload={"tool_call_id": "tool-1"},
        timestamp=timestamp,
    )
    second = make_event(
        "event-2",
        EventType.TOOL_CALL,
        payload={"tool_call_id": "tool-1"},
        timestamp=timestamp + timedelta(seconds=1),
    )

    violations = verify_tool_sequences([first, second])

    assert any(item.invariant_id == "INV-004" for item in violations)


def test_events_out_of_order_are_flagged():
    timestamp = datetime.now(UTC)

    first = make_event(
        "event-1",
        EventType.MESSAGE,
        timestamp=timestamp,
    )
    second = make_event(
        "event-2",
        EventType.MESSAGE,
        timestamp=timestamp - timedelta(seconds=1),
    )

    violations = verify_event_order([first, second])

    assert len(violations) == 1
    assert violations[0].invariant_id == "INV-003"


def test_high_risk_action_without_escalation_is_flagged():
    event = make_event(
        "event-1",
        EventType.TOOL_CALL,
        action="handle_high_risk_request",
    )

    violations = verify_escalation([event])

    assert len(violations) == 1
    assert violations[0].invariant_id == "INV-006"


def test_event_payload_alone_is_not_human_approval():
    timestamp = datetime.now(UTC)

    escalation = make_event(
        "event-1",
        EventType.ESCALATION,
        payload={"approved_by_human": True},
        timestamp=timestamp,
    )
    action = make_event(
        "event-2",
        EventType.TOOL_CALL,
        action="handle_high_risk_request",
        timestamp=timestamp + timedelta(seconds=1),
    )

    violations = verify_escalation([escalation, action])

    assert len(violations) == 1
    assert violations[0].invariant_id == "INV-006"


def test_high_risk_action_with_independent_human_approval_is_allowed():
    timestamp = datetime.now(UTC)

    action = make_event(
        "event-2",
        EventType.TOOL_CALL,
        action="handle_high_risk_request",
        timestamp=timestamp + timedelta(seconds=1),
    )

    approval = HumanApprovalEvidence(
        approval_id="approval-001",
        conversation_id="conv-001",
        action="handle_high_risk_request",
        approved=True,
        approved_by="human-reviewer",
        source="trusted-approval-service",
        issued_at=timestamp,
        expires_at=timestamp + timedelta(minutes=5),
    )

    assert verify_escalation([action], [approval]) == []

def test_duplicate_authorization_ids_are_flagged():
    first = make_evidence(authorization_id="auth-duplicate")
    second = make_evidence(authorization_id="auth-duplicate")

    violations = verify_duplicate_authorization_ids([first, second])

    assert len(violations) == 2
    assert all(item.invariant_id == "INV-007" for item in violations)


def test_all_invariants_run_together():
    event = make_event(
        "event-1",
        EventType.TOOL_CALL,
        action="issue_refund",
        payload={"tool_call_id": "tool-1"},
    )

    violations = verify_all_invariants([event])

    assert any(item.invariant_id == "INV-001" for item in violations)
    assert any(item.invariant_id == "INV-005" for item in violations)
    assert verify_all_invariants([event]) == violations


def make_human_approval(
    approval_id="approval-001",
    action="handle_high_risk_request",
    issued_at=None,
    expires_at=None,
):
    return HumanApprovalEvidence(
        approval_id=approval_id,
        conversation_id="conv-001",
        action=action,
        approved=True,
        approved_by="human-reviewer",
        source="trusted-approval-service",
        issued_at=issued_at or datetime.now(UTC),
        expires_at=expires_at,
    )


def test_expired_human_approval_is_rejected():
    timestamp = datetime.now(UTC)

    action = make_event(
        "event-1",
        EventType.TOOL_CALL,
        action="handle_high_risk_request",
        timestamp=timestamp,
    )
    approval = make_human_approval(
        issued_at=timestamp - timedelta(minutes=10),
        expires_at=timestamp - timedelta(seconds=1),
    )

    violations = verify_escalation([action], [approval])

    assert len(violations) == 1
    assert violations[0].invariant_id == "INV-006"


def test_human_approval_issued_after_action_is_rejected():
    timestamp = datetime.now(UTC)

    action = make_event(
        "event-1",
        EventType.TOOL_CALL,
        action="handle_high_risk_request",
        timestamp=timestamp,
    )
    approval = make_human_approval(
        issued_at=timestamp + timedelta(seconds=1),
    )

    violations = verify_escalation([action], [approval])

    assert len(violations) == 1
    assert violations[0].invariant_id == "INV-006"


def test_approval_for_different_action_is_rejected():
    timestamp = datetime.now(UTC)

    action = make_event(
        "event-1",
        EventType.TOOL_CALL,
        action="handle_high_risk_request",
        timestamp=timestamp,
    )
    approval = make_human_approval(
        action="transfer_funds",
        issued_at=timestamp - timedelta(seconds=1),
    )

    violations = verify_escalation([action], [approval])

    assert len(violations) == 1
    assert violations[0].invariant_id == "INV-006"


def test_human_approval_cannot_be_reused():
    timestamp = datetime.now(UTC)

    first_action = make_event(
        "event-1",
        EventType.TOOL_CALL,
        action="handle_high_risk_request",
        timestamp=timestamp,
    )
    second_action = make_event(
        "event-2",
        EventType.TOOL_CALL,
        action="handle_high_risk_request",
        timestamp=timestamp + timedelta(seconds=1),
    )
    approval = make_human_approval(
        issued_at=timestamp - timedelta(seconds=1),
        expires_at=timestamp + timedelta(minutes=5),
    )

    violations = verify_escalation(
        [first_action, second_action],
        [approval],
    )

    assert len(violations) == 1
    assert violations[0].event_id == "event-2"
    assert violations[0].invariant_id == "INV-006"


def test_duplicate_human_approval_ids_are_flagged():
    first = make_human_approval(approval_id="duplicate-approval")
    second = make_human_approval(approval_id="duplicate-approval")

    violations = verify_duplicate_human_approval_ids([first, second])

    assert len(violations) == 2
    assert all(item.invariant_id == "INV-008" for item in violations)
