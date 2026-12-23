"""
Model router: pick a model tier from simple, explainable signals.
Reference: Implementation & Operations, IMP-12 (Model Routing Implementation)

The router is deliberately rule-based so every decision can be explained to
a reviewer and replayed in a test. Tier names map to model ids through
configuration (MODEL_TIER_SIMPLE etc. or the `tiers` argument); prices are
optional configuration too, because they change often and differ by contract.
The keyword weights and thresholds below are illustrative starting points:
tune them on your own traffic and evaluation set (IMP-15).
"""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from dataclasses import dataclass
from enum import StrEnum

import structlog
from prometheus_client import Counter, Histogram

log = structlog.get_logger()

ROUTING_DECISIONS = Counter("model_routing_decisions_total", "Routing decisions", ["complexity", "model"])
ROUTING_LATENCY = Histogram("model_routing_duration_seconds", "Routing decision duration")
MODEL_UPGRADES = Counter("model_upgrades_total", "Model upgrades after quality-gate failures")


class Complexity(StrEnum):
    SIMPLE = "simple"
    MEDIUM = "medium"
    COMPLEX = "complex"


@dataclass(frozen=True)
class ModelTier:
    model: str
    max_tokens: int
    # Optional: price per 1,000 tokens in your billing currency, from your contract.
    cost_per_1k_input: float | None = None
    cost_per_1k_output: float | None = None
    supports_tools: bool = True


def default_tiers() -> dict[Complexity, ModelTier]:
    """Tier -> model mapping from environment, with neutral placeholder ids."""
    return {
        Complexity.SIMPLE: ModelTier(os.getenv("MODEL_TIER_SIMPLE", "small-model"), 300),
        Complexity.MEDIUM: ModelTier(os.getenv("MODEL_TIER_MEDIUM", "medium-model"), 800),
        Complexity.COMPLEX: ModelTier(os.getenv("MODEL_TIER_COMPLEX", "large-model"), 1500),
    }


def approx_token_count(text: str) -> int:
    """Rough count (about four characters per token for English). Offline-safe."""
    return max(1, len(text) // 4) if text else 0


def tiktoken_counter(encoding: str = "o200k_base") -> Callable[[str], int]:
    """Exact counts for OpenAI-family tokenisers. Downloads the encoding on first use."""
    import tiktoken

    enc = tiktoken.get_encoding(encoding)
    return lambda text: len(enc.encode(text))


class ModelRouter:
    COMPLEX_INDICATORS = {
        "explain": 0.3,
        "compare": 0.4,
        "analyse": 0.5,
        "analyze": 0.5,
        "multiple": 0.3,
        "detailed": 0.3,
        "why": 0.2,
        "how does": 0.3,
        "what if": 0.4,
        "difference between": 0.4,
        "step by step": 0.3,
        "calculate": 0.3,
        "summarise": 0.2,
        "summarize": 0.2,
    }

    # Whole-phrase matches for short, routine intents.
    SIMPLE_PATTERNS = [
        r"^what('s| is) my balance\??$",
        r"^show (my )?(recent )?transactions\??$",
        r"^(yes|no|ok|okay|thanks|thank you|hello|hi|help)[.!?]*$",
    ]

    def __init__(
        self,
        tiers: dict[Complexity, ModelTier] | None = None,
        token_counter: Callable[[str], int] = approx_token_count,
    ):
        self.tiers = tiers or default_tiers()
        self.count_tokens = token_counter

    def route(self, query: str, context: dict | None = None, require_tools: bool = False) -> dict:
        context = context or {}
        with ROUTING_LATENCY.time():
            query_tokens = self.count_tokens(query)
            context_tokens = self._count_context_tokens(context)
            complexity, signals = self._classify(query, context, query_tokens)
            tier = self.tiers[complexity]
            if require_tools and not tier.supports_tools:
                complexity, tier = self._next_tool_capable(complexity)
                signals.append("upgraded: tools required")

            ROUTING_DECISIONS.labels(complexity=complexity.value, model=tier.model).inc()
            log.info("model_routing_decision", complexity=complexity.value, model=tier.model,
                     query_tokens=query_tokens, context_tokens=context_tokens)
            return {
                "selected_model": tier.model,
                "complexity": complexity.value,
                "reasoning": "; ".join(signals) or "no complexity signals",
                "max_tokens": tier.max_tokens,
                "token_counts": {"query": query_tokens, "context": context_tokens},
            }

    def _next_tool_capable(self, current: Complexity) -> tuple[Complexity, ModelTier]:
        order = list(Complexity)
        for c in order[order.index(current):]:
            if self.tiers[c].supports_tools:
                return c, self.tiers[c]
        raise ValueError("no configured tier supports tool calling")

    def _count_context_tokens(self, context: dict) -> int:
        items = context.get("history", []) + context.get("retrieved_docs", [])
        return sum(self.count_tokens(i.get("content", "")) for i in items)

    def _classify(self, query: str, context: dict, tokens: int) -> tuple[Complexity, list[str]]:
        q = query.strip().lower()
        if any(re.match(p, q) for p in self.SIMPLE_PATTERNS):
            return Complexity.SIMPLE, ["matched routine intent"]

        score, signals = 0.0, []
        for phrase, weight in self.COMPLEX_INDICATORS.items():
            if re.search(rf"\b{re.escape(phrase)}\b", q):
                score += weight
                signals.append(f"keyword '{phrase}'")
        if tokens > 500:
            score += 0.3
            signals.append("long query")
        elif tokens > 200:
            score += 0.1
        if len(context.get("retrieved_docs", [])) > 5:
            score += 0.3
            signals.append("many retrieved documents")
        if len(context.get("history", [])) > 5:
            score += 0.2
            signals.append("long conversation")

        if score >= 0.6:
            return Complexity.COMPLEX, signals
        if score >= 0.3 or tokens > 100:
            return Complexity.MEDIUM, signals
        return Complexity.SIMPLE, signals

    def estimate_cost(self, input_tokens: int, output_tokens: int, complexity: Complexity) -> float | None:
        """Estimated cost, or None when no price is configured for the tier."""
        tier = self.tiers[complexity]
        if tier.cost_per_1k_input is None or tier.cost_per_1k_output is None:
            return None
        return input_tokens / 1000 * tier.cost_per_1k_input + output_tokens / 1000 * tier.cost_per_1k_output


class QualityGate:
    """Heuristic response checks that can trigger one retry on a larger tier."""

    UPGRADE_PATH = {"simple": "medium", "medium": "complex", "complex": "complex"}

    def __init__(self, threshold: float = 0.7):
        self.threshold = threshold

    def assess_quality(self, response: dict, min_chars: int = 50) -> dict:
        content = response.get("content") or ""
        checks = {
            "not_empty": (len(content.strip()) > 10, 0.3),
            "not_unknown": ("i don't know" not in content.lower(), 0.2),
            "not_refused": ("i cannot" not in content.lower(), 0.2),
            "completed": (response.get("finish_reason") == "stop", 0.2),
            "adequate_length": (len(content) >= min_chars, 0.1),
        }
        score = round(sum(w for ok, w in checks.values() if ok), 4)
        # A refusal or an "I don't know" is a hard failure: the other checks
        # (not empty, completed, adequate length) can still add up to the
        # threshold, which previously let a refusal scoring exactly 0.7 pass
        # at a threshold of 0.7. No combination of passing checks may offset
        # that, so check it separately from the weighted score.
        hard_fail = not (checks["not_refused"][0] and checks["not_unknown"][0])
        return {
            "score": score,
            "passed": score >= self.threshold and not hard_fail,
            "failed_checks": [name for name, (ok, _) in checks.items() if not ok],
        }

    def should_upgrade(self, response: dict, current_complexity: str) -> bool:
        assessment = self.assess_quality(response)
        if not assessment["passed"] and current_complexity != "complex":
            MODEL_UPGRADES.inc()
            log.info("model_upgrade_triggered", **assessment)
            return True
        return False

    def get_upgrade_complexity(self, current: str) -> str:
        return self.UPGRADE_PATH.get(current, "complex")
