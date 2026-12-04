import pytest
from pydantic import ValidationError

from voxguard.domain.policy import (
    Policy,
    PolicyRule,
    RuleEffect,
)


def test_valid_policy_rule():
    rule = PolicyRule(
        rule_id="RULE-001",
        description="Money transfers require approval",
        action="transfer_money",
        effect=RuleEffect.REQUIRE_APPROVAL,
        requires_authorization=True,
    )

    assert rule.action == "transfer_money"
    assert rule.effect == RuleEffect.REQUIRE_APPROVAL
    assert rule.requires_authorization is True


def test_valid_policy_creation():
    policy = Policy(
        policy_id="POL-001",
        name="Banking Agent Policy",
        rules=[
            PolicyRule(
                rule_id="RULE-001",
                description="Block unauthorized transfers",
                action="transfer_money",
                effect=RuleEffect.DENY,
            )
        ],
    )

    assert policy.policy_id == "POL-001"
    assert len(policy.rules) == 1


def test_policy_rejects_invalid_effect():
    with pytest.raises(ValidationError):
        PolicyRule(
            rule_id="RULE-002",
            description="Invalid rule",
            action="transfer_money",
            effect="maybe",
        )


def test_policy_uses_independent_rule_lists():
    first = Policy(
        policy_id="POL-001",
        name="Policy One",
    )
    second = Policy(
        policy_id="POL-002",
        name="Policy Two",
    )

    first.rules.append(
        PolicyRule(
            rule_id="RULE-003",
            description="Allow account balance checks",
            action="check_balance",
            effect=RuleEffect.ALLOW,
        )
    )

    assert len(first.rules) == 1
    assert len(second.rules) == 0


def test_policy_rejects_unexpected_fields():
    with pytest.raises(ValidationError):
        Policy(
            policy_id="POL-003",
            name="Invalid Policy",
            unknown_field="unexpected",
        )