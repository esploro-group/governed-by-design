"""
Deterministic policy checks for agent tool calls.
Reference: Implementation & Operations, IMP-5 (Policy Enforcement), IMP-14 (Orchestration), IMP-21 (Payment Agent)

The LLM proposes a tool call; this module decides whether it may run. The
decision is made by code from the jurisdiction profile, never by the model.

Two implementations share one interface:
- LocalToolPolicy: evaluates in-process from a JurisdictionProfile. Useful
  for tests and as a fallback rule set.
- OpaToolPolicy: asks Open Policy Agent (policies/payment/limits.rego) over
  HTTP and fails closed if OPA cannot be reached.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from enum import StrEnum
from typing import Any, Protocol

from governance.jurisdiction import JurisdictionProfile

# Tools that only read data. Anything not listed here or in MONEY_MOVING_TOOLS
# is denied by default.
READ_ONLY_TOOLS = frozenset({
    "get_account_balance",
    "get_transaction_history",
    "get_transfer_status",
    "verify_customer_identity",
})
MONEY_MOVING_TOOLS = frozenset({"transfer_funds", "initiate_transfer"})


class Effect(StrEnum):
    ALLOW = "allow"
    DENY = "deny"
    ESCALATE = "escalate"  # hold for human approval


@dataclass(frozen=True)
class PolicyDecision:
    effect: Effect
    reasons: tuple[str, ...] = ()
    obligations: tuple[str, ...] = ()  # e.g. "step_up_auth", "confirm_new_payee"
    policy_id: str = "tool_policy"

    @property
    def allowed(self) -> bool:
        return self.effect is Effect.ALLOW

    def as_dict(self) -> dict[str, Any]:
        return {
            "effect": self.effect.value,
            "reasons": list(self.reasons),
            "obligations": list(self.obligations),
            "policy_id": self.policy_id,
        }


@dataclass
class ToolCallContext:
    """Facts about the caller that the model must not be able to set."""

    customer_id: str
    customer_segment: str | None = None
    authenticated: bool = False
    daily_total: Decimal = Decimal("0")
    known_payees: frozenset[str] = field(default_factory=frozenset)


class ToolPolicy(Protocol):
    def evaluate(self, tool_name: str, args: dict[str, Any], ctx: ToolCallContext) -> PolicyDecision: ...


def _amount(args: dict[str, Any]) -> Decimal | None:
    try:
        return Decimal(str(args.get("amount")))
    except (InvalidOperation, TypeError):
        return None


class LocalToolPolicy:
    """In-process rules driven entirely by the jurisdiction profile."""

    def __init__(self, profile: JurisdictionProfile):
        self.profile = profile

    def evaluate(self, tool_name: str, args: dict[str, Any], ctx: ToolCallContext) -> PolicyDecision:
        if not ctx.authenticated:
            return PolicyDecision(Effect.DENY, ("customer not authenticated",))

        if tool_name in READ_ONLY_TOOLS:
            return PolicyDecision(Effect.ALLOW)

        if tool_name not in MONEY_MOVING_TOOLS:
            return PolicyDecision(Effect.DENY, (f"tool '{tool_name}' is not on the allow-list",))

        amount = _amount(args)
        if amount is None or amount <= 0:
            return PolicyDecision(Effect.DENY, ("amount must be a positive number",))

        limits = self.profile.limits_for(ctx.customer_segment)
        reasons: list[str] = []
        if amount > limits.single:
            reasons.append(f"amount exceeds single-payment limit of {limits.single} {self.profile.currency}")
        if ctx.daily_total + amount > limits.daily:
            reasons.append(f"amount would exceed daily limit of {limits.daily} {self.profile.currency}")
        if reasons:
            return PolicyDecision(Effect.DENY, tuple(reasons))

        obligations: list[str] = []
        if amount > self.profile.step_up_auth_threshold:
            obligations.append("step_up_auth")
        payee = args.get("to_account")
        if self.profile.new_payee_requires_confirmation and payee not in ctx.known_payees:
            obligations.append("confirm_new_payee")

        if amount > self.profile.human_review_threshold:
            return PolicyDecision(
                Effect.ESCALATE,
                (f"amount above human-review threshold of {self.profile.human_review_threshold} "
                 f"{self.profile.currency}",),
                tuple(obligations),
            )
        return PolicyDecision(Effect.ALLOW, (), tuple(obligations))


class OpaToolPolicy:
    """Asks OPA for a decision. Any failure is a deny (fail closed)."""

    def __init__(self, base_url: str, client: Any = None, timeout: float = 2.0):
        import httpx

        self.url = base_url.rstrip("/") + "/v1/data/payment/limits/decision"
        self.client = client or httpx.Client(timeout=timeout)

    def evaluate(self, tool_name: str, args: dict[str, Any], ctx: ToolCallContext) -> PolicyDecision:
        if tool_name in READ_ONLY_TOOLS:
            return PolicyDecision(Effect.ALLOW if ctx.authenticated else Effect.DENY, policy_id="opa")
        payload = {
            "input": {
                "action": "payment.initiate",
                "tool": tool_name,
                "amount": float(_amount(args) or 0),
                "customer_id": ctx.customer_id,
                "customer_segment": ctx.customer_segment,
                "authenticated": ctx.authenticated,
                "daily_total": float(ctx.daily_total),
                "is_new_recipient": args.get("to_account") not in ctx.known_payees,
            }
        }
        try:
            response = self.client.post(self.url, json=payload)
            response.raise_for_status()
            result = response.json().get("result")
        except Exception as exc:  # noqa: BLE001 - any failure must deny
            return PolicyDecision(Effect.DENY, (f"policy engine unavailable: {type(exc).__name__}",), policy_id="opa")
        if not isinstance(result, dict) or "effect" not in result:
            return PolicyDecision(Effect.DENY, ("policy engine returned no decision",), policy_id="opa")
        try:
            effect = Effect(result["effect"])
        except ValueError:
            logging.getLogger(__name__).warning("Unknown OPA effect %r for tool %r", result["effect"], tool_name)
            return PolicyDecision(Effect.DENY, ("policy engine returned an unknown effect",), policy_id="opa")
        return PolicyDecision(
            effect,
            tuple(result.get("reasons", [])),
            tuple(result.get("obligations", [])),
            policy_id="opa",
        )
