from decimal import Decimal

import httpx
import pytest

from governance.tool_policy import Effect, LocalToolPolicy, OpaToolPolicy, ToolCallContext


@pytest.fixture
def policy(uk):
    return LocalToolPolicy(uk)


@pytest.fixture
def ctx():
    return ToolCallContext(customer_id="C-1", customer_segment="retail", authenticated=True,
                           known_payees=frozenset({"ACC-KNOWN"}))


def transfer(amount, to="ACC-KNOWN"):
    return {"from_account": "ACC-1", "to_account": to, "amount": amount}


def test_read_only_tool_allowed(policy, ctx):
    assert policy.evaluate("get_account_balance", {"account_id": "A"}, ctx).effect is Effect.ALLOW


def test_unauthenticated_denied(policy, ctx):
    ctx.authenticated = False
    assert policy.evaluate("get_account_balance", {}, ctx).effect is Effect.DENY


def test_unknown_tool_denied_by_default(policy, ctx):
    d = policy.evaluate("close_account", {}, ctx)
    assert d.effect is Effect.DENY and "allow-list" in d.reasons[0]


def test_small_transfer_to_known_payee_allowed(policy, ctx):
    d = policy.evaluate("transfer_funds", transfer(50), ctx)
    assert d.effect is Effect.ALLOW and d.obligations == ()


def test_new_payee_and_step_up_obligations(policy, ctx):
    d = policy.evaluate("transfer_funds", transfer(2000, to="ACC-NEW"), ctx)
    assert d.effect is Effect.ALLOW
    assert set(d.obligations) == {"step_up_auth", "confirm_new_payee"}


@pytest.mark.parametrize("amount", [0, -5, "abc", None])
def test_invalid_amount_denied(policy, ctx, amount):
    assert policy.evaluate("transfer_funds", transfer(amount), ctx).effect is Effect.DENY


def test_over_segment_limit_denied(policy, ctx):
    assert policy.evaluate("transfer_funds", transfer(6000), ctx).effect is Effect.DENY


def test_daily_limit_counts_earlier_payments(policy, ctx):
    ctx.daily_total = Decimal("9000")
    assert policy.evaluate("transfer_funds", transfer(1500), ctx).effect is Effect.DENY


def test_above_review_threshold_escalates(policy, ctx):
    ctx.customer_segment = "business"
    d = policy.evaluate("transfer_funds", transfer(20000), ctx)
    assert d.effect is Effect.ESCALATE and "human-review" in d.reasons[0]


def test_opa_client_maps_decision(ctx):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/data/payment/limits/decision"
        return httpx.Response(200, json={"result": {"effect": "escalate", "reasons": ["r"], "obligations": []}})

    opa = OpaToolPolicy("http://opa:8181", client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert opa.evaluate("transfer_funds", transfer(20000), ctx).effect is Effect.ESCALATE


def test_opa_client_fails_closed(ctx):
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down")

    opa = OpaToolPolicy("http://opa:8181", client=httpx.Client(transport=httpx.MockTransport(handler)))
    d = opa.evaluate("transfer_funds", transfer(10), ctx)
    assert d.effect is Effect.DENY and "unavailable" in d.reasons[0]


def test_opa_client_empty_result_denies(ctx):
    opa = OpaToolPolicy("http://opa:8181", client=httpx.Client(
        transport=httpx.MockTransport(lambda r: httpx.Response(200, json={}))))
    assert opa.evaluate("transfer_funds", transfer(10), ctx).effect is Effect.DENY


def test_opa_client_unknown_effect_denies_and_warns(ctx, caplog):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"result": {"effect": "defer"}})

    opa = OpaToolPolicy("http://opa:8181", client=httpx.Client(transport=httpx.MockTransport(handler)))
    assert opa.evaluate("transfer_funds", transfer(10), ctx).effect is Effect.DENY
    assert any(
        r.levelname == "WARNING" and "defer" in r.message and "transfer_funds" in r.message
        for r in caplog.records
    )
