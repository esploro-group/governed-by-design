"""The gated MCP servers, called in-process through the MCP SDK's Client (SDK v2)."""

import json
from contextlib import asynccontextmanager

import httpx
import pytest
from mcp import Client, ClientSession
from mcp.client.streamable_http import streamable_http_client
from mcp.server.auth.middleware.auth_context import auth_context_var
from mcp.server.auth.middleware.bearer_auth import AuthenticatedUser
from mcp.server.auth.provider import AccessToken

from closegate_bank.auth import parse_caller_tokens, resolve_actor_id
from closegate_bank.servers import build_http_app, demo_gate, kyc_server, payment_server


def payload(result):
    if getattr(result, "structured_content", None):
        return result.structured_content
    return json.loads(result.content[0].text)


class Caller:
    """Stands in for the transport's authenticated identity."""

    def __init__(self, actor_id):
        self.actor_id = actor_id

    def __call__(self):
        return self.actor_id


async def test_tools_publish_their_tier():
    async with Client(payment_server(demo_gate())) as client:
        tools = {t.name: t for t in (await client.list_tools()).tools}
    assert tools["initiate_transfer"].meta["tier"] == "T0"
    assert tools["approve_payment"].meta["tier"] == "T2"
    assert tools["approve_payment"].annotations.destructive_hint is True
    assert "actor" not in json.dumps(tools["approve_payment"].input_schema)  # identity is not an argument


async def test_payment_agent_end_to_end():
    gate = demo_gate()
    caller = Caller("llm:payment-agent")
    async with Client(payment_server(gate, caller)) as client:
        small = payload(await client.call_tool(
            "initiate_transfer", {"from_account": "ACC-CURRENT-1", "to_account": "ACC-SAVINGS-1", "amount": "20"}))
        big = payload(await client.call_tool(
            "initiate_transfer", {"from_account": "ACC-CURRENT-1", "to_account": "ACC-SAVINGS-1",
                                  "amount": "12000"}))
        too_big = payload(await client.call_tool(
            "initiate_transfer", {"from_account": "ACC-CURRENT-1", "to_account": "ACC-SAVINGS-1",
                                  "amount": "30000"}))
        self_approve = payload(await client.call_tool(
            "approve_payment", {"payment_id": big["payment_id"], "rationale": "approved"}))
        caller.actor_id = "human:ops-alice"  # the operations console, a different session
        approved = payload(await client.call_tool(
            "approve_payment", {"payment_id": big["payment_id"], "rationale": "Verified with the customer."}))

    assert small["status"] == "submitted"
    assert big["status"] == "pending_approval" and big["requires_human_approval"] is True
    assert big["policy"]["reason"] == "MATERIALITY_OVER_THRESHOLD"
    assert too_big["status"] == "refused"
    assert self_approve["policy"]["reason"] == "SOD_SAME_ACTOR"
    assert approved["status"] == "submitted"
    events = [(r["actor_id"], r["event_type"]) for r in gate.audit.rows(big["payment_id"])]
    assert events == [
        ("llm:payment-agent", "PAYMENT_PROPOSED"),
        ("engine:payment-release", "APPROVAL_REQUIRED"),
        ("llm:payment-agent", "POLICY_VIOLATION"),
        ("human:ops-alice", "PAYMENT_RELEASED"),
    ]


async def test_kyc_agent_end_to_end():
    gate = demo_gate()
    async with Client(kyc_server(gate, Caller("llm:kyc-agent"))) as client:
        status = payload(await client.call_tool("check_application_status", {"application_id": "APP-1001"}))
        other = payload(await client.call_tool("check_application_status", {"application_id": "APP-2002"}))
        compliance = payload(await client.call_tool("check_compliance_status", {"application_id": "APP-1001"}))
        upload = payload(await client.call_tool(
            "create_upload_session", {"application_id": "APP-1001", "document_type": "proof_of_address"}))
        discount = payload(await client.call_tool(
            "disposition_screening_alert",
            {"alert_id": "ALT-1", "disposition": "false_positive", "rationale": "different person"}))
    assert status["stage"] == "Documents requested"
    assert other["status"] == "refused"
    assert set(compliance) == {"status", "compliance"}  # nothing else leaks
    assert upload["upload_url"].startswith("https://")
    assert discount["status"] == "pending_approval"
    assert all(r["policy_id"] == "gbd-bank-agent-tools" for r in gate.audit.rows())


@asynccontextmanager
async def _http_session(app, headers: dict[str, str]):
    """Open an in-process Streamable HTTP MCP session against an ASGI app."""
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://127.0.0.1:8090",
        headers=headers,
    ) as http_client:
        async with streamable_http_client("http://127.0.0.1:8090/mcp", http_client=http_client) as (
            read_stream,
            write_stream,
        ):
            async with ClientSession(read_stream, write_stream) as session:
                await session.initialize()
                yield session


async def test_http_per_caller_bearer_tokens_end_to_end():
    """Each HTTP caller's bearer token binds its own actor id in closegate and audit."""
    gate = demo_gate()
    server = payment_server(gate)
    tokens = {"tok-agent": "llm:payment-agent", "tok-alice": "human:ops-alice"}
    app = build_http_app(server, caller_tokens=tokens, stateless_http=True)

    async with server.session_manager.run():
        async with _http_session(app, {"Authorization": "Bearer tok-agent"}) as agent:
            big = payload(await agent.call_tool(
                "initiate_transfer",
                {"from_account": "ACC-CURRENT-1", "to_account": "ACC-SAVINGS-1", "amount": "12000"},
            ))
            # Agent cannot spoof X-Actor-Id to approve its own payment.
            spoofed = payload(await agent.call_tool(
                "approve_payment",
                {"payment_id": big["payment_id"], "rationale": "self-approve"},
            ))

        async with _http_session(
            app,
            {"Authorization": "Bearer tok-agent", "X-Actor-Id": "human:ops-alice"},
        ) as spoofing_agent:
            header_spoof = payload(await spoofing_agent.call_tool(
                "approve_payment",
                {"payment_id": big["payment_id"], "rationale": "spoofed header"},
            ))

        async with _http_session(app, {"Authorization": "Bearer tok-alice"}) as alice:
            approved = payload(await alice.call_tool(
                "approve_payment",
                {"payment_id": big["payment_id"], "rationale": "Verified with the customer."},
            ))

    assert big["status"] == "pending_approval"
    assert spoofed["policy"]["reason"] == "SOD_SAME_ACTOR"
    assert header_spoof["policy"]["reason"] == "SOD_SAME_ACTOR"
    assert approved["status"] == "submitted"
    assert [(r["actor_id"], r["event_type"]) for r in gate.audit.rows(big["payment_id"])] == [
        ("llm:payment-agent", "PAYMENT_PROPOSED"),
        ("engine:payment-release", "APPROVAL_REQUIRED"),
        ("llm:payment-agent", "POLICY_VIOLATION"),
        ("llm:payment-agent", "POLICY_VIOLATION"),
        ("human:ops-alice", "PAYMENT_RELEASED"),
    ]


async def test_http_caller_tokens_reject_unauthenticated_requests():
    gate = demo_gate()
    server = payment_server(gate)
    app = build_http_app(server, caller_tokens={"tok-agent": "llm:payment-agent"}, stateless_http=True)

    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://127.0.0.1:8090",
    ) as client:
        no_auth = await client.post("/mcp", json={})
        bad_auth = await client.post("/mcp", headers={"Authorization": "Bearer wrong"}, json={})

    assert no_auth.status_code == 401
    assert "Bearer" in no_auth.headers["www-authenticate"]
    assert bad_auth.status_code == 401


async def test_http_unauthenticated_mode_ignores_x_actor_id_and_cannot_approve():
    """Without configured auth tokens, X-Actor-Id is ignored so nobody can claim to be human."""
    gate = demo_gate()
    server = payment_server(gate)
    app = build_http_app(server, stateless_http=True)

    async with server.session_manager.run():
        async with _http_session(app, {}) as agent:
            held = payload(await agent.call_tool(
                "initiate_transfer",
                {"from_account": "ACC-CURRENT-1", "to_account": "ACC-SAVINGS-1", "amount": "12000"},
            ))
        async with _http_session(app, {"X-Actor-Id": "human:ops-alice"}) as spoofed_human:
            refused = payload(await spoofed_human.call_tool(
                "approve_payment",
                {"payment_id": held["payment_id"], "rationale": "spoofed unauthenticated header"},
            ))

    assert held["status"] == "pending_approval"
    assert refused["policy"]["reason"] == "SOD_SAME_ACTOR"
    assert all(r["actor_id"] != "human:ops-alice" for r in gate.audit.rows(held["payment_id"]))
    assert gate.audit.rows(held["payment_id"])[-1]["actor_id"] == "llm:payment-agent"


async def test_http_service_token_with_x_actor_id_header():
    """Service bearer token + X-Actor-Id matches closegate's own HTTP gateway contract."""
    gate = demo_gate()
    server = payment_server(gate)
    app = build_http_app(server, auth_token="svc-secret", stateless_http=True)

    async with server.session_manager.run():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://127.0.0.1:8090",
        ) as raw:
            missing_actor = await raw.post("/mcp", headers={"Authorization": "Bearer svc-secret"}, json={})
            bad_prefix = await raw.post(
                "/mcp",
                headers={"Authorization": "Bearer svc-secret", "X-Actor-Id": "ops-alice"},
                json={},
            )
            bad_token = await raw.post(
                "/mcp",
                headers={"Authorization": "Bearer wrong", "X-Actor-Id": "human:ops-alice"},
                json={},
            )

        async with _http_session(
            app,
            {"Authorization": "Bearer svc-secret", "X-Actor-Id": "llm:payment-agent"},
        ) as agent:
            held = payload(await agent.call_tool(
                "initiate_transfer",
                {"from_account": "ACC-CURRENT-1", "to_account": "ACC-SAVINGS-1", "amount": "12000"},
            ))

        async with _http_session(
            app,
            {"Authorization": "Bearer svc-secret", "X-Actor-Id": "human:ops-bob"},
        ) as bob:
            approved = payload(await bob.call_tool(
                "approve_payment",
                {"payment_id": held["payment_id"], "rationale": "Checked payee and amount."},
            ))

    assert missing_actor.status_code == 400
    assert bad_prefix.status_code == 400
    assert bad_token.status_code == 401
    assert approved["status"] == "submitted"
    assert gate.audit.rows(held["payment_id"])[0]["actor_id"] == "llm:payment-agent"
    assert gate.audit.rows(held["payment_id"])[-1]["actor_id"] == "human:ops-bob"


async def test_http_kyc_server_records_authenticated_caller():
    gate = demo_gate()
    server = kyc_server(gate)
    tokens = {"tok-kyc": "llm:kyc-agent", "tok-analyst": "human:aml-alice"}
    app = build_http_app(server, caller_tokens=tokens, stateless_http=True)

    async with server.session_manager.run():
        async with _http_session(app, {"Authorization": "Bearer tok-kyc"}) as agent:
            escalated = payload(await agent.call_tool(
                "disposition_screening_alert",
                {"alert_id": "ALT-1", "disposition": "false_positive", "rationale": "different dob"},
            ))
        async with _http_session(app, {"Authorization": "Bearer tok-analyst"}) as analyst:
            resolved = payload(await analyst.call_tool(
                "disposition_screening_alert",
                {"alert_id": "ALT-1", "disposition": "false_positive", "rationale": "Verified passport mismatch."},
            ))

    assert escalated["status"] == "pending_approval"
    assert resolved["status"] == "discounted"
    assert [(r["actor_id"], r["event_type"]) for r in gate.audit.rows("ALT-1")] == [
        ("llm:kyc-agent", "APPROVAL_REQUIRED"),
        ("human:aml-alice", "ALERT_DISCOUNTED"),
    ]


def test_resolve_actor_id_reads_mcp_oauth_access_token():
    access_token = AccessToken(token="jwt", client_id="svc-client", scopes=[], subject="human:oauth-jane")
    reset = auth_context_var.set(AuthenticatedUser(access_token))
    try:
        assert resolve_actor_id(lambda: "llm:fallback") == "human:oauth-jane"
    finally:
        auth_context_var.reset(reset)


def test_parse_caller_tokens_formats_and_validation():
    assert parse_caller_tokens(None) == {}
    assert parse_caller_tokens('{"t1": "llm:agent", "t2": "human:alice"}') == {
        "t1": "llm:agent",
        "t2": "human:alice",
    }
    assert parse_caller_tokens("t1=llm:agent, t2=human:alice") == {
        "t1": "llm:agent",
        "t2": "human:alice",
    }
    with pytest.raises(ValueError):
        parse_caller_tokens("t1=unprefixed")
    with pytest.raises(ValueError):
        parse_caller_tokens("malformed_entry")
    with pytest.raises(ValueError, match="duplicate"):
        parse_caller_tokens("t1=llm:agent, t1=human:alice")
    with pytest.raises(ValueError, match="duplicate"):
        parse_caller_tokens('{"t1": "llm:agent", "t1": "human:alice"}')
