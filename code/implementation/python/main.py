"""
Python AI services (FastAPI).
Reference: Implementation & Operations, IMP-6, IMP-8, IMP-9, IMP-12, IMP-13, IMP-14

    uvicorn main:app --port 8000

Core endpoints (safety, PII redaction, routing, tool-policy checks, health)
need only requirements.txt and run without API keys. /api/v1/llm/* needs
DEFAULT_MODEL and a provider key. The agent and RAG services need
requirements-ml.txt and are not wired here; see agents/orchestrator.py and
rag/retriever.py.
"""

from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

import structlog
from fastapi import Depends, FastAPI, HTTPException, Request
from prometheus_client import make_asgi_app
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from agents.llm_gateway import LLMConfig, LLMGateway
from governance.jurisdiction import JurisdictionProfile, load_jurisdiction
from governance.tool_policy import LocalToolPolicy, OpaToolPolicy, ToolCallContext, ToolPolicy
from routing.router import ModelRouter
from safety.classifier import SafetyClassifier

log = structlog.get_logger()


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    jurisdiction: str = "uk"
    opa_url: str = ""  # empty: evaluate tool policy in-process
    use_presidio: bool = True
    enable_toxicity_model: bool = False
    otel_enabled: bool = False


@dataclass
class Services:
    profile: JurisdictionProfile
    safety: SafetyClassifier
    router: ModelRouter
    policy: ToolPolicy
    llm: LLMGateway


# ---- Request models --------------------------------------------------------

class TextIn(BaseModel):
    text: str = Field(..., min_length=1, max_length=32000)

class RoutingIn(BaseModel):
    query: str = Field(..., min_length=1)
    context: dict[str, Any] | None = None

class ToolCallIn(BaseModel):
    tool: str
    args: dict[str, Any] = {}
    # In production these come from the authenticated session, not the request body.
    customer_id: str
    customer_segment: str | None = None
    authenticated: bool = False
    daily_total: Decimal = Decimal("0")
    known_payees: list[str] = []

class CompletionIn(BaseModel):
    prompt: str = Field(..., min_length=1, max_length=32000)
    model: str | None = None
    max_tokens: int = Field(500, ge=1, le=4096)
    temperature: float = Field(0.0, ge=0.0, le=2.0)
    system_prompt: str | None = None


def build_services(settings: Settings) -> Services:
    from safety.classifier import build_pii_detector

    profile = load_jurisdiction(settings.jurisdiction)
    toxicity = SafetyClassifier.load_toxicity_model() if settings.enable_toxicity_model else None
    safety = SafetyClassifier(
        pii_detector=build_pii_detector(profile.pii_entities, prefer_presidio=settings.use_presidio),
        toxicity_fn=toxicity,
        max_message_chars=profile.max_message_chars,
    )
    policy: ToolPolicy = OpaToolPolicy(settings.opa_url) if settings.opa_url else LocalToolPolicy(profile)
    return Services(profile, safety, ModelRouter(), policy, LLMGateway(LLMConfig()))


def create_app(settings: Settings | None = None, services: Services | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.services = services or build_services(settings)
        log.info("started", jurisdiction=app.state.services.profile.id)
        yield

    app = FastAPI(title="Implementation & Operations AI services", version="0.2.0", lifespan=lifespan)
    app.mount("/metrics", make_asgi_app())
    if settings.otel_enabled:
        from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor

        FastAPIInstrumentor.instrument_app(app)

    def svc(request: Request) -> Services:
        return request.app.state.services

    # ---- Endpoints ---------------------------------------------------------

    @app.post("/api/v1/safety/classify")
    async def classify(body: TextIn, s: Services = Depends(svc)):
        """IMP-8: layered input classification."""
        return await s.safety.classify(body.text)

    @app.post("/api/v1/safety/anonymize")
    async def anonymize(body: TextIn, s: Services = Depends(svc)):
        """IMP-9: replace detected personal data with entity placeholders."""
        return {"anonymized_text": s.safety.anonymize_pii(body.text)}

    @app.post("/api/v1/routing/select")
    async def route(body: RoutingIn, s: Services = Depends(svc)):
        """IMP-12: rule-based model tier selection."""
        return s.router.route(body.query, body.context or {})

    @app.post("/api/v1/policy/tool-call")
    async def tool_call_policy(body: ToolCallIn, s: Services = Depends(svc)):
        """IMP-5: deterministic decision for a proposed tool call."""
        ctx = ToolCallContext(
            customer_id=body.customer_id,
            customer_segment=body.customer_segment,
            authenticated=body.authenticated,
            daily_total=body.daily_total,
            known_payees=frozenset(body.known_payees),
        )
        return s.policy.evaluate(body.tool, body.args, ctx).as_dict()

    @app.get("/api/v1/jurisdiction")
    async def jurisdiction(s: Services = Depends(svc)):
        p = s.profile
        return {"id": p.id, "currency": p.currency, "allowed_regions": list(p.allowed_regions),
                "human_review_threshold": str(p.human_review_threshold), "retention": p.retention}

    @app.post("/api/v1/llm/complete")
    async def complete(body: CompletionIn, s: Services = Depends(svc)):
        """IMP-6: completion through the gateway. Input is safety-checked first."""
        check = await s.safety.classify(body.prompt)
        if not check["is_safe"]:
            raise HTTPException(status_code=422, detail="input failed safety checks")
        try:
            return await s.llm.complete(**body.model_dump())
        except ValueError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc
        except Exception as exc:  # noqa: BLE001
            log.error("llm_completion_failed", error_type=type(exc).__name__)
            raise HTTPException(status_code=502, detail="LLM completion failed") from exc

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    @app.get("/ready")
    async def ready(request: Request):
        return {"ready": getattr(request.app.state, "services", None) is not None}

    return app


app = create_app()
