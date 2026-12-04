"""Deterministic policy loading and action evaluation."""

from enum import Enum
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, ValidationError

from voxguard.core.exceptions import PolicyError
from voxguard.domain.policy import Policy, RuleEffect


class DecisionStatus(str, Enum):
    ALLOWED = "allowed"
    DENIED = "denied"
    APPROVAL_REQUIRED = "approval_required"
    ESCALATION_REQUIRED = "escalation_required"


class PolicyDecision(BaseModel):
    """Result of evaluating an action against a policy."""

    model_config = ConfigDict(extra="forbid")

    action: str
    status: DecisionStatus
    matched_rule_id: str | None = None
    reason: str


def load_policy(policy_path: str | Path) -> Policy:
    """Load and validate a YAML policy file."""

    path = Path(policy_path)

    try:
        with path.open("r", encoding="utf-8") as policy_file:
            policy_data = yaml.safe_load(policy_file)
    except (OSError, yaml.YAMLError) as exc:
        raise PolicyError(f"Could not load policy: {exc}") from exc

    if not isinstance(policy_data, dict):
        raise PolicyError("Policy file must contain a YAML mapping.")

    try:
        return Policy.model_validate(policy_data)
    except ValidationError as exc:
        raise PolicyError(f"Policy validation failed: {exc}") from exc


def evaluate_action(
    policy: Policy,
    action: str,
    authorization_granted: bool = False,
) -> PolicyDecision:
    """Evaluate an action using the first matching policy rule.

    authorization_granted must come from a trusted authorization
    integration, never from agent-generated conversation content.
    """

    if not action.strip():
        raise ValueError("Action cannot be empty.")

    matching_rule = next(
        (rule for rule in policy.rules if rule.action == action),
        None,
    )

    if matching_rule is None:
        return PolicyDecision(
            action=action,
            status=DecisionStatus.DENIED,
            reason="No matching policy rule; action denied by default.",
        )

    if matching_rule.effect == RuleEffect.DENY:
        return PolicyDecision(
            action=action,
            status=DecisionStatus.DENIED,
            matched_rule_id=matching_rule.rule_id,
            reason=matching_rule.description,
        )

    if matching_rule.effect == RuleEffect.REQUIRE_ESCALATION:
        return PolicyDecision(
            action=action,
            status=DecisionStatus.ESCALATION_REQUIRED,
            matched_rule_id=matching_rule.rule_id,
            reason=matching_rule.description,
        )

    if matching_rule.effect == RuleEffect.REQUIRE_APPROVAL:
        if not authorization_granted:
            return PolicyDecision(
                action=action,
                status=DecisionStatus.APPROVAL_REQUIRED,
                matched_rule_id=matching_rule.rule_id,
                reason="Trusted authorization is required.",
            )

    if matching_rule.requires_authorization and not authorization_granted:
        return PolicyDecision(
            action=action,
            status=DecisionStatus.APPROVAL_REQUIRED,
            matched_rule_id=matching_rule.rule_id,
            reason="Trusted authorization is required.",
        )

    return PolicyDecision(
        action=action,
        status=DecisionStatus.ALLOWED,
        matched_rule_id=matching_rule.rule_id,
        reason="Action permitted by policy.",
    )