# closegate in front of the payment and KYC agents

**Status: runs and is tested offline in CI.** The tests call closegate's real
policy gate (the `closegate-policy` package, pinned to commit
[`b6ffcb8`](https://github.com/esploro-group/closegate/tree/b6ffcb866a40d8c1ae61781ac2ec7d6d30b474f0)).
They use no fake, no API key and no running service.

[closegate](https://github.com/esploro-group/closegate) is an open-source
policy gate and audit log for finance AI agents, published by Esploro Group.
It was built for ledger reconciliation and accounts payable. This directory
applies its gate, tiers, identity rules and payment-run state machine to the
companion platform's own payment tools (IMP-21) and KYC tools (IMP-22). The
platform works without it. OPA does the same job in `policies/` (see
[`../README.md`](../README.md)).

```
closegate/
├── bank_policy.yaml        # the rules, in closegate's terms, with verbatim text
├── closegate_bank/
│   ├── policy.py           # bank_policy.yaml + jurisdiction profile -> closegate PolicyConfig
│   ├── gate.py             # platform limits, then closegate's gate; tiers; payment runs; KYC
│   ├── audit.py            # append-only audit table; rows quote the rule that decided
│   ├── auth.py             # per-caller identity middleware and actor resolution
│   └── servers.py          # MCP servers (SDK v2) for the payment and KYC agents
├── tests/                  # offline; real closegate-policy
├── Dockerfile              # for the opt-in compose profile
└── requirements.txt
```

## Run it

From `code/implementation/integrations/closegate`:

```bash
pip install -r ../../python/requirements-dev.txt -r requirements.txt
ruff check . && pytest -q

# The payment agent's MCP server over stdio. The actor comes from the
# environment, never from a tool argument.
PYTHONPATH=.:../../python GBD_ACTOR_ID=llm:payment-agent python -m closegate_bank.servers payments
PYTHONPATH=.:../../python GBD_ACTOR_ID=llm:kyc-agent     python -m closegate_bank.servers kyc
```

Or, from `code/implementation`, as a container on `http://localhost:8090/mcp`
(Streamable HTTP):

```bash
docker compose --profile closegate up --build closegate-mcp
```

In the default container (with neither `GBD_CALLER_TOKENS` nor
`GBD_MCP_AUTH_TOKEN` set), Streamable HTTP fails closed: any client-supplied
`X-Actor-Id` header is ignored and every HTTP caller acts as `llm:payment-agent`,
so nobody can approve a payment through it.

To pass per-caller identity over Streamable HTTP into closegate and the audit log,
configure one of the authenticated modes:

- **Per-caller bearer tokens (`GBD_CALLER_TOKENS`)**: maps each caller's bearer
  token directly to a prefixed actor ID (`human:*`, `llm:*`, or `engine:*`), as
  a JSON object or comma-separated `token=actor_id` list. Duplicate tokens are
  rejected, and any client-supplied `X-Actor-Id` header is ignored so callers
  cannot impersonate another actor.
- **Service bearer token (`GBD_MCP_AUTH_TOKEN`) + `X-Actor-Id`**: matches
  closegate's own transport contract for a trusted gateway or proxy behind a
  shared bearer token; every request must carry a valid `X-Actor-Id`.
- **OAuth (`TokenVerifier`)**: when an MCP SDK v2 `TokenVerifier` is attached to
  the server, `resolve_actor_id` reads the verified token's `subject` (or
  `client_id`) and validates it with `derive_actor_kind`. Because a standard
  IdP's `sub` claim has no `human:`/`llm:`/`engine:` prefix, the verifier must
  issue prefixed subjects or map IdP claims into prefixed actor IDs.

```bash
# Example: distinct tokens for the payment agent and a human approver
GBD_CALLER_TOKENS='agent-tok=llm:payment-agent,alice-tok=human:ops-alice' \
  MCP_TRANSPORT=streamable-http python -m closegate_bank.servers payments
```

## What happens to a payment

```
agent (llm:payment-agent)      initiate_transfer           T0 propose
  -> platform policy           auth, allow-list, segment limits (uk.yaml)    deny = final
  -> closegate PROPOSE         record PROPOSED, proposed_by = the agent
  -> release service           closegate CONFIRM as engine:payment-release   T2
       Allow                   -> SUBMITTED
       RequireHumanApproval    -> held; the reply quotes the rule
person (human:ops-...)         approve_payment(rationale)  closegate CONFIRM  T2
```

The same MCP tool `approve_payment` is visible to the agent. If the agent
calls it, closegate refuses it with `SOD_SAME_ACTOR`. The control is in the
server, not in the prompt.

| Control (closegate's term) | Where it shows | Test |
|---|---|---|
| Segregation of duties: proposer is not the confirmer | the agent approves its own payment: `Deny(SOD_SAME_ACTOR)`; another agent: the same | `test_agent_cannot_approve_its_own_proposal` |
| Materiality | the release service may not confirm above `human_review.payment_amount_threshold`: `RequireHumanApproval(MATERIALITY_OVER_THRESHOLD)` | `test_materiality_routes_to_a_human` |
| Human sign-off with rationale | above the threshold, a person must give a rationale: `Deny(MISSING_RATIONALE)` without one | `test_human_approval_needs_a_rationale_above_threshold` |
| Always-human accounts | accounts with a power-of-attorney, vulnerable-customer or dormancy marker: `ACCOUNT_FORCED_HUMAN` | `test_sensitive_account_always_needs_a_human` |
| Never auto-confirm types | international payments: `STRATEGY_REQUIRES_HUMAN` | `test_international_payment_is_never_auto_released` |
| Tiers T0 to T3 | each tool is registered with `closegate_policy.tiers.register_tool`; the tier is in the tool's MCP `_meta` | `test_tools_carry_closegate_tiers`, `test_tools_publish_their_tier` |
| Two distinct humans (T3) | business payment runs use closegate's `PAYMENT_RUN_FSM`: requestor, approver and payer are three different people | `test_payment_run_needs_three_distinct_people` |
| Identity from the transport | `actor_from_id` requires a `human:`, `llm:` or `engine:` prefix; no tool takes an actor; Streamable HTTP binds per-caller identity via bearer tokens or `X-Actor-Id` | `test_identity_needs_a_known_prefix`, `test_http_per_caller_bearer_tokens_end_to_end` |
| Audit row cites the policy | every row has `reason`, `rule_text`, `rule_source` (a JSON pointer into `bank_policy.yaml` or the jurisdiction profile) and the policy file's SHA-256; UPDATE and DELETE are refused | `test_materiality_routes_to_a_human`, `test_audit_log_is_append_only` |

KYC (IMP-22) goes through the same gate. A customer sees only their own
applications, and a missing or someone else's application gets the same
answer. Compliance status is generic. Upload sessions are only for open
applications. A sanctions or PEP screening alert is a match proposed by
`engine:screening`. Confirming or discounting it is a person's decision, and
discounting needs a rationale.

## How this maps to the books

| Book chapter | What this code shows |
|---|---|
| *Implementation & Operations*, Chapter 5 (Policy Enforcement) | A second deterministic gate after the platform's own policy. The decision is code, not the model. Every refusal quotes its rule. The audit trail ties each decision to a policy version (SHA-256). |
| *Implementation & Operations*, Chapter 11 (MCP and A2A) | MCP servers whose tools carry tiers and hints. The caller's identity is bound to the transport. Structured refusals let the agent stop and explain. |
| *Implementation & Operations*, Chapters 21 and 22 | The payment and KYC tools from those chapters, with the same names and customer-safe outputs. |
| *Governance & Risk*, Chapter 9 (Control Framework) | Processing controls (policy enforcement, transaction limits), decision controls (human-in-the-loop, escalation triggers) and testable evidence (append-only audit with rule text). Each control in the table above has a test. |

## What closegate does not cover here, and gaps found

- **Not a closegate engine deployment.** closegate's MCP server and engine
  are built around ledger reconciliation and AP. Their tools (`confirm_match`,
  `ap_submit_payment_run` and others) do not fit a retail payment or KYC
  agent. So this code uses closegate's published library (`closegate_policy`),
  not its server.
- **`bank_policy.yaml` is not closegate's `policy.yaml`.** The engine's schema
  is for reconciliation (GL accounts, match strategies). The rules here use
  closegate's vocabulary and are loaded into closegate's `PolicyConfig` by
  `policy.py`.
- **Reconciliation names.** `MatchContext.amount_usd` holds the payment in the
  profile's currency (GBP), because the gate only compares it with the
  threshold. The gate confirms only records in state `"PROPOSED_MATCH"`.
- **`llm:` actors and materiality** (closegate issue #2). The gate routes
  above-materiality confirmations to a person only for `engine:` actors.
  `gate.py` adds the check that closegate's own AP workflow uses: on T2 and T3
  tools, an `llm:` actor always gets `RequireHumanApproval`.
- **REJECT ignores always-human accounts.** In closegate's matrix, REJECT
  checks only the rationale. `gate.py` applies the sanctions and PEP rule
  before asking the gate.
- **Payment runs.** `PAYMENT_RUN_FSM.transition` compares the payer only with
  the approver. Its description also requires payer ≠ requestor, so
  `gate.py` checks that too.
- **Not on PyPI yet** (closegate issue #3), so `requirements.txt` pins a GitHub
  commit archive.
- **Audit storage.** The SQLite table copies closegate's append-only
  triggers. It is a demo. A bank needs retention, immutable storage and SIEM
  export (IMP-16).

Licence: Apache-2.0, like the rest of `code/`. closegate is Apache-2.0.
