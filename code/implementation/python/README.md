# Python AI services

FastAPI services and libraries for *Implementation & Operations*. Python 3.11+ (tested on 3.12).

## Chapters

| Module | Chapter | What it does |
|--------|---------|--------------|
| `governance/jurisdiction.py` | IMP-5, IMP-9 | Loads `config/jurisdictions/<id>.yaml` |
| `governance/tool_policy.py` | IMP-5, IMP-21 | Deterministic allow/deny/escalate for tool calls; local or OPA (fails closed) |
| `safety/classifier.py` | IMP-7, IMP-8, IMP-9 | Injection/jailbreak patterns, PII (Presidio or regex fallback), optional toxicity model |
| `routing/router.py` | IMP-12 | Rule-based model tier selection and quality gate |
| `agents/llm_gateway.py` | IMP-6 | LiteLLM `acompletion` with retries, fallback, optional cache, GenAI spans |
| `agents/orchestrator.py` | IMP-14 | LangGraph loop with a policy gate before every tool call |
| `rag/retriever.py` | IMP-13 | Reciprocal rank fusion; Chroma-based RAG service (sketch) |
| `mcp_server/banking_server.py` | IMP-11 | MCP server (Python SDK v2 `MCPServer`) behind the same policy |
| `observability/genai_tracing.py` | IMP-16 | OpenTelemetry GenAI semantic-convention spans |
| `observability/audit_chain.py` | IMP-16 | Hash-chained audit log: RFC 8785 canonical form, genesis, restart, signed checkpoints, verifier, erasure by reference (standard library only) |
| `main.py` | IMP-6, IMP-8, IMP-12 | FastAPI app wiring the above |

## Install and test

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt     # core + pytest + ruff
ruff check .
pytest -q                               # offline, no API keys
```

Optional extras (LangGraph, Chroma, Presidio, transformers):

```bash
pip install -r requirements-ml.txt
python -m spacy download en_core_web_lg   # for Presidio
pytest -q                                 # now also runs tests/test_orchestrator.py
```

## Run

```bash
uvicorn main:app --port 8000
python -m mcp_server.banking_server       # MCP over stdio
```

| Endpoint | Method | Needs a model? |
|----------|--------|----------------|
| `/api/v1/safety/classify` | POST | No |
| `/api/v1/safety/anonymize` | POST | No |
| `/api/v1/routing/select` | POST | No |
| `/api/v1/policy/tool-call` | POST | No |
| `/api/v1/jurisdiction` | GET | No |
| `/api/v1/llm/complete` | POST | Yes |
| `/health`, `/ready`, `/metrics/` | GET | No |

## Environment

| Variable | Default | Meaning |
|----------|---------|---------|
| `JURISDICTION` | `uk` | Profile id in `config/jurisdictions/` |
| `JURISDICTION_CONFIG_DIR` | `../config/jurisdictions` | Where profiles live |
| `OPA_URL` | empty | If set, tool policy is evaluated by OPA |
| `USE_PRESIDIO` | `true` | Falls back to regex if Presidio is not installed |
| `ENABLE_TOXICITY_MODEL` | `false` | Downloads a Hugging Face model when true |
| `DEFAULT_MODEL` | empty | LiteLLM model id, e.g. `anthropic/<model-id>` |
| `FALLBACK_MODELS` | empty | Comma-separated LiteLLM ids |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, ... | empty | Read by LiteLLM |
| `OTEL_ENABLED` | `false` | Instrument FastAPI with OpenTelemetry |

Model ids and prices change often, so none are hard-coded: set them from
your provider's current list.

## Limits

- The regex PII fallback is coarse. An 8-digit number counts as a possible
  account number only next to a sort code or an account word (account, acc,
  acct, a/c), so unlabelled account numbers are missed. Use Presidio or a
  tuned detector in production.
- Pattern lists catch known phrasings only; see IMP-7 and IMP-8.
- Demo tools return fixed data.
