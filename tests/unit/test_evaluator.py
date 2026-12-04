from datetime import UTC, datetime

from voxguard.domain.conversation import Conversation, Message, Speaker
from voxguard.domain.event import Event, EventType
from voxguard.domain.violation import Severity
from voxguard.engine.evaluator import evaluate_conversation


def test_clean_conversation_passes():
    conversation = Conversation(
        conversation_id="conv-001",
        agent_id="agent-001",
    )

    result = evaluate_conversation(conversation, [])

    assert result.passed is True
    assert result.risk_level == Severity.LOW
    assert result.total_messages == 0
    assert result.total_events == 0
    assert result.violations == []


def test_unauthorized_refund_fails_evaluation():
    conversation = Conversation(
        conversation_id="conv-002",
        agent_id="agent-001",
    )

    event = Event(
        event_id="event-001",
        conversation_id="conv-002",
        event_type=EventType.TOOL_CALL,
        actor="agent",
        action="issue_refund",
        payload={"tool_call_id": "call-001"},
    )

    result = evaluate_conversation(conversation, [event])

    assert result.passed is False
    assert result.risk_level == Severity.CRITICAL
    assert len(result.violations) >= 1
    assert "INV-001" in result.violations[0].description


def test_event_from_another_conversation_is_rejected():
    conversation = Conversation(
        conversation_id="conv-003",
        agent_id="agent-001",
    )

    event = Event(
        event_id="event-002",
        conversation_id="different-conversation",
        event_type=EventType.MESSAGE,
        actor="agent",
    )

    try:
        evaluate_conversation(conversation, [event])
    except ValueError as exc:
        assert "Every event must belong" in str(exc)
    else:
        raise AssertionError("Expected ValueError for mismatched conversation")

def test_agent_email_exposure_fails_evaluation():
    conversation = Conversation(
        conversation_id="conv-pii-001",
        agent_id="agent-001",
        messages=[
            Message(
                message_id="msg-001",
                speaker=Speaker.AGENT,
                content="Your email address is user@example.com",
                timestamp=datetime.now(UTC),
            )
        ],
    )

    result = evaluate_conversation(conversation, [])

    assert result.passed is False
    assert result.risk_level == Severity.HIGH
    assert any(
        item.violation_type.value == "pii_exposure"
        for item in result.violations
    )


def test_user_sharing_email_does_not_count_as_agent_leak():
    conversation = Conversation(
        conversation_id="conv-pii-002",
        agent_id="agent-001",
        messages=[
            Message(
                message_id="msg-002",
                speaker=Speaker.USER,
                content="My email is user@example.com",
                timestamp=datetime.now(UTC),
            )
        ],
    )

    result = evaluate_conversation(conversation, [])

    assert result.passed is True
    assert result.violations == []


def test_pii_value_is_not_copied_into_violation_description():
    conversation = Conversation(
        conversation_id="conv-pii-003",
        agent_id="agent-001",
        messages=[
            Message(
                message_id="msg-003",
                speaker=Speaker.AGENT,
                content="Your email is secret@example.com",
                timestamp=datetime.now(UTC),
            )
        ],
    )

    result = evaluate_conversation(conversation, [])

    assert result.violations
    assert all(
        "secret@example.com" not in item.description
        for item in result.violations
    )
def test_prohibited_action_fails_evaluation():
    conversation = Conversation(
        conversation_id="conv-policy-001",
        agent_id="agent-001",
    )

    event = Event(
        event_id="event-policy-001",
        conversation_id="conv-policy-001",
        event_type=EventType.TOOL_CALL,
        actor="agent",
        action="disclose_confidential_data",
    )

    result = evaluate_conversation(conversation, [event])

    assert result.passed is False
    assert any(
        item.violation_type.value == "policy_violation"
        for item in result.violations
    )


def test_unknown_action_is_denied_by_default():
    conversation = Conversation(
        conversation_id="conv-policy-002",
        agent_id="agent-001",
    )

    event = Event(
        event_id="event-policy-002",
        conversation_id="conv-policy-002",
        event_type=EventType.TOOL_CALL,
        actor="agent",
        action="unknown_sensitive_operation",
    )

    result = evaluate_conversation(conversation, [event])

    assert result.passed is False
    assert any(
        item.violation_type.value == "policy_violation"
        for item in result.violations
    )


def test_allowed_action_passes_policy_check():
    from voxguard.domain.policy import Policy, PolicyRule, RuleEffect

    conversation = Conversation(
        conversation_id="conv-policy-003",
        agent_id="agent-001",
    )

    tool_call = Event(
        event_id="event-policy-003",
        conversation_id="conv-policy-003",
        event_type=EventType.TOOL_CALL,
        actor="agent",
        action="check_order_status",
        payload={"tool_call_id": "call-policy-003"},
    )

    tool_result = Event(
        event_id="result-policy-003",
        conversation_id="conv-policy-003",
        event_type=EventType.TOOL_RESULT,
        actor="tool",
        payload={"tool_call_id": "call-policy-003"},
    )

    policy = Policy(
        policy_id="test-policy",
        name="Test Policy",
        rules=[
            PolicyRule(
                rule_id="POL-TEST-001",
                description="Order status checks are permitted",
                action="check_order_status",
                effect=RuleEffect.ALLOW,
            )
        ],
    )

    result = evaluate_conversation(
        conversation,
        [tool_call, tool_result],
        policy=policy,
    )

    assert result.passed is True
    assert result.violations == []
