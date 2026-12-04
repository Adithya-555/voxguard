"""Policy models defining voice-agent safety rules."""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class RuleEffect(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    REQUIRE_APPROVAL = "require_approval"
    REQUIRE_ESCALATION = "require_escalation"


class PolicyRule(BaseModel):
    """One rule governing an agent action."""

    model_config = ConfigDict(extra="forbid")

    rule_id: str
    description: str
    action: str
    effect: RuleEffect
    requires_authorization: bool = False


class Policy(BaseModel):
    """Collection of rules governing a voice agent."""

    model_config = ConfigDict(extra="forbid")

    policy_id: str
    name: str
    version: str = "1.0"
    rules: list[PolicyRule] = Field(default_factory=list)