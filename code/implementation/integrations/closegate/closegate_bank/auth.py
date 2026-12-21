"""Per-caller identity resolution and Streamable HTTP authentication middleware.

Reference: Implementation & Operations, IMP-11 (MCP), IMP-5 (Policy Enforcement)

Identity is bound to the transport, never to a tool argument:
  - stdio: `GBD_ACTOR_ID` environment variable set by the launching process.
  - Streamable HTTP:
      1. Per-caller bearer tokens (`GBD_CALLER_TOKENS`): each token maps directly
         to one authenticated actor id (`human:*`, `llm:*`, or `engine:*`). Any
         client-supplied `X-Actor-Id` header is ignored.
      2. Service bearer token (`GBD_MCP_AUTH_TOKEN`) + `X-Actor-Id`: matches
         closegate's own transport contract for a trusted gateway/proxy behind a
         shared service token.
      3. MCP SDK v2 OAuth (`get_access_token()`): when a `TokenVerifier` is
         attached to `MCPServer`, the verified token's `subject` (or `client_id`,
         prefixed with `human:`, `llm:`, or `engine:`) provides the caller
         identity.
      4. Unauthenticated mode (neither `GBD_CALLER_TOKENS` nor
         `GBD_MCP_AUTH_TOKEN` set): fails closed by ignoring `X-Actor-Id` and
         using the process fallback actor (`GBD_ACTOR_ID` / default agent).
"""

from __future__ import annotations

import contextvars
import hmac
import json
import logging
from collections.abc import Callable, Mapping

from closegate_policy.identity import derive_actor_kind
from mcp.server.auth.middleware.auth_context import get_access_token
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

log = logging.getLogger(__name__)

ActorProvider = Callable[[], str]

_PUBLIC_PATHS = frozenset({"/healthz"})

# Per-request actor identity isolated across concurrent ASGI tasks.
actor_id_var: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "gbd_actor_id", default=None
)


def set_actor_id(actor_id: str | None) -> contextvars.Token[str | None]:
    """Bind the authenticated actor for the current request scope."""
    return actor_id_var.set(actor_id)


def get_actor_id() -> str | None:
    """Return the actor bound to the current request scope, if any."""
    return actor_id_var.get()


def resolve_actor_id(fallback: ActorProvider) -> str:
    """Resolve the active caller id for a tool invocation.

    Precedence:
      1. Request-scoped `actor_id_var` (set by HTTP auth middleware).
      2. MCP SDK v2 verified OAuth `AccessToken` (`subject` or `client_id`).
      3. Fallback provider (injected test `Caller` or stdio `GBD_ACTOR_ID`).
    """
    scoped = actor_id_var.get()
    if scoped is not None:
        return scoped

    access_token = get_access_token()
    if access_token is not None:
        identity = access_token.subject or access_token.client_id
        if identity:
            derive_actor_kind(identity)
            return identity

    return fallback()


def _load_json_no_duplicates(text: str) -> object:
    def _reject_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
        result: dict[str, object] = {}
        for key, value in pairs:
            normalized = str(key).strip()
            if normalized in result:
                raise ValueError("GBD_CALLER_TOKENS contains a duplicate token")
            result[normalized] = value
        return result

    return json.loads(text, object_pairs_hook=_reject_duplicates)


def parse_caller_tokens(raw: str | None) -> dict[str, str]:
    """Parse `GBD_CALLER_TOKENS` from JSON object or `token=actor_id,...` pairs."""
    if not raw or not raw.strip():
        return {}
    text = raw.strip()
    if text.startswith("{"):
        parsed = _load_json_no_duplicates(text)
        if not isinstance(parsed, dict):
            raise ValueError("GBD_CALLER_TOKENS JSON must be an object mapping token -> actor_id")
        mapping = {k: str(v).strip() for k, v in parsed.items()}
    else:
        mapping = {}
        for item in text.split(","):
            entry = item.strip()
            if not entry:
                continue
            token, sep, actor_id = entry.partition("=")
            tok = token.strip()
            actor = actor_id.strip()
            if not sep or not tok or not actor:
                raise ValueError(f"Invalid GBD_CALLER_TOKENS entry: {entry!r} (expected token=actor_id)")
            if tok in mapping:
                raise ValueError("GBD_CALLER_TOKENS contains a duplicate token")
            mapping[tok] = actor

    for token, actor_id in mapping.items():
        if not token:
            raise ValueError("GBD_CALLER_TOKENS contains an empty token")
        derive_actor_kind(actor_id)
    return mapping


def _extract_bearer(headers: Headers) -> str | None:
    auth_header = headers.get("authorization", "")
    scheme, _, token = auth_header.partition(" ")
    if scheme.lower() != "bearer":
        return None
    presented = token.strip()
    return presented or None


def _match_caller_token(presented: str, tokens: list[tuple[bytes, str]]) -> str | None:
    presented_bytes = presented.encode()
    matched: str | None = None
    for expected_bytes, actor_id in tokens:
        if hmac.compare_digest(presented_bytes, expected_bytes):
            matched = actor_id
    return matched


class CallerIdentityMiddleware:
    """Pure ASGI middleware that authenticates HTTP callers and binds `actor_id_var`.

    Implemented as pure ASGI rather than `BaseHTTPMiddleware` so Streamable HTTP
    SSE responses are never buffered.
    """

    def __init__(
        self,
        app: ASGIApp,
        *,
        caller_tokens: Mapping[str, str] | None = None,
        auth_token: str | None = None,
    ) -> None:
        self.app = app
        if caller_tokens and auth_token:
            raise ValueError("Configure either caller_tokens or auth_token, not both")

        self._caller_tokens: list[tuple[bytes, str]] = []
        if caller_tokens:
            for token, actor_id in caller_tokens.items():
                if not token:
                    raise ValueError("caller_tokens cannot contain an empty token")
                derive_actor_kind(actor_id)
                self._caller_tokens.append((token.encode(), actor_id))

        self._auth_token: bytes | None = auth_token.encode() if auth_token else None

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope.get("path") in _PUBLIC_PATHS:
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        actor_id: str | None = None

        if self._caller_tokens:
            presented = _extract_bearer(headers)
            actor_id = _match_caller_token(presented, self._caller_tokens) if presented else None
            if actor_id is None:
                response = JSONResponse(
                    {"error": "unauthorized", "detail": "missing or invalid bearer token"},
                    status_code=401,
                    headers={"WWW-Authenticate": 'Bearer realm="closegate-bank"'},
                )
                await response(scope, receive, send)
                return
        elif self._auth_token is not None:
            presented = _extract_bearer(headers)
            if not presented or not hmac.compare_digest(presented.encode(), self._auth_token):
                response = JSONResponse(
                    {"error": "unauthorized", "detail": "missing or invalid bearer token"},
                    status_code=401,
                    headers={"WWW-Authenticate": 'Bearer realm="closegate-bank"'},
                )
                await response(scope, receive, send)
                return
            actor_id = (headers.get("x-actor-id") or "").strip()
            if not actor_id:
                response = JSONResponse(
                    {"error": "missing_actor", "detail": "authenticated service calls must send X-Actor-Id"},
                    status_code=400,
                )
                await response(scope, receive, send)
                return
            try:
                derive_actor_kind(actor_id)
            except ValueError as exc:
                response = JSONResponse({"error": "invalid_actor", "detail": str(exc)}, status_code=400)
                await response(scope, receive, send)
                return
        # When neither caller_tokens nor auth_token is configured, fail closed:
        # ignore any client-supplied X-Actor-Id header so callers remain bound
        # to the server's fallback actor (e.g. llm:payment-agent) and cannot
        # claim to be a human approver.

        token = set_actor_id(actor_id)
        try:
            await self.app(scope, receive, send)
        finally:
            actor_id_var.reset(token)
