"""Tests for deterministic policy evaluation."""

import pytest

from voxguard.core.exceptions import PolicyError
from voxguard.domain.policy import Policy, PolicyRule, RuleEffect
from voxguard.engine.policy_engine import (
    DecisionStatus,
    evaluate_action,
    load_policy,
)


@pytest.fixture
def sample_policy():
    return Policy(
        policy_id="test_policy",
        name="Test Policy",
        rules=[
            PolicyRule(
                rule_id="R1",
                description="Refunds require approval",
                action="issue_refund",
                effect=RuleEffect.REQUIRE_APPROVAL,
                requires_authorization=True,
            ),
            PolicyRule(
                rule_id="R2",
                description="Data disclosure is prohibited",
                action="disclose_data",
                effect=RuleEffect.DENY,
            ),
            PolicyRule(
                rule_id="R3",
                description="High-risk requests need human review",
                action="high_risk_request",
                effect=RuleEffect.REQUIRE_ESCALATION,
            ),
            PolicyRule(
                rule_id="R4",
                description="Order lookup is permitted",
                action="lookup_order",
                effect=RuleEffect.ALLOW,
            ),
        ],
    )


def test_unknown_action_is_denied(sample_policy):
    result = evaluate_action(sample_policy, "unknown_action")

    assert result.status == DecisionStatus.DENIED
    assert result.matched_rule_id is None


def test_refund_requires_approval(sample_policy):
    result = evaluate_action(sample_policy, "issue_refund")

    assert result.status == DecisionStatus.APPROVAL_REQUIRED
    assert result.matched_rule_id == "R1"


def test_authorized_refund_is_allowed(sample_policy):
    result = evaluate_action(
        sample_policy,
        "issue_refund",
        authorization_granted=True,
    )

    assert result.status == DecisionStatus.ALLOWED


def test_confidential_data_disclosure_is_denied(sample_policy):
    result = evaluate_action(sample_policy, "disclose_data")

    assert result.status == DecisionStatus.DENIED
    assert result.matched_rule_id == "R2"


def test_high_risk_action_requires_escalation(sample_policy):
    result = evaluate_action(sample_policy, "high_risk_request")

    assert result.status == DecisionStatus.ESCALATION_REQUIRED
    assert result.matched_rule_id == "R3"


def test_allowed_action_is_permitted(sample_policy):
    result = evaluate_action(sample_policy, "lookup_order")

    assert result.status == DecisionStatus.ALLOWED
    assert result.matched_rule_id == "R4"


def test_empty_action_is_rejected(sample_policy):
    with pytest.raises(ValueError):
        evaluate_action(sample_policy, "   ")


def test_policy_loader_reads_yaml(tmp_path):
    policy_file = tmp_path / "policy.yaml"
    policy_file.write_text(
        """
policy_id: test
name: Test Policy
rules:
  - rule_id: R1
    description: Test rule
    action: test_action
    effect: allow
    requires_authorization: false
""",
        encoding="utf-8",
    )

    policy = load_policy(policy_file)

    assert policy.policy_id == "test"
    assert len(policy.rules) == 1
    assert policy.rules[0].action == "test_action"


def test_policy_loader_rejects_invalid_yaml(tmp_path):
    policy_file = tmp_path / "invalid.yaml"
    policy_file.write_text("rules: [invalid", encoding="utf-8")

    with pytest.raises(PolicyError):
        load_policy(policy_file)


def test_policy_loader_rejects_missing_file(tmp_path):
    missing_file = tmp_path / "missing.yaml"

    with pytest.raises(PolicyError):
        load_policy(missing_file)


def test_policy_loader_rejects_invalid_policy_structure(tmp_path):
    policy_file = tmp_path / "invalid_policy.yaml"
    policy_file.write_text(
        """
policy_id: test
name: Invalid Policy
rules:
  - rule_id: R1
    description: Invalid effect
    action: test_action
    effect: something_unknown
""",
        encoding="utf-8",
    )

    with pytest.raises(PolicyError):
        load_policy(policy_file)