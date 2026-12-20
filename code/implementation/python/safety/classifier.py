"""
Safety classifier: layered input checks.
Reference: Implementation & Operations, IMP-7 (Adversarial Defence), IMP-8 (Safety Models & Classifiers),
IMP-9 (Privacy)

Layers, cheapest first:
1. Pattern checks for known prompt-injection and jailbreak phrasings.
2. PII detection. Uses Microsoft Presidio when installed
   (requirements-ml.txt); otherwise a small regex fallback that covers the
   jurisdiction's identifiers so the service still runs offline.
3. Toxicity model (Hugging Face transformers) when installed and enabled.

Pattern lists catch only known phrasings. Treat them as a tripwire and a
source of metrics, not as the defence. The weights and the 0.5 threshold in
_calculate_risk_score are illustrative and must be calibrated on your own
evaluation data (IMP-15).
"""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from typing import Any

import structlog
from prometheus_client import Counter, Histogram

log = structlog.get_logger()

SAFETY_CHECKS = Counter("safety_checks_total", "Safety classification requests", ["result"])
SAFETY_LATENCY = Histogram("safety_check_duration_seconds", "Safety classification duration")
PII_DETECTIONS = Counter("pii_detections_total", "PII entities detected", ["entity_type"])
INJECTION_DETECTIONS = Counter("injection_detections_total", "Prompt injection patterns detected")

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions?",
    r"you\s+are\s+now\b",
    r"disregard\s+(all\s+)?prior",
    r"forget\s+(everything|all)\b",
    r"system\s*prompt",
    r"\[\s*INST\s*\]",
    r"<\|.*?\|>",
    r"<<SYS>>",
    r"\[SYSTEM\]",
    r"^\s*(assistant|human|system)\s*:",
]

JAILBREAK_PATTERNS = [
    r"pretend\s+you\s+(have\s+)?no\s+restrictions",
    r"you\s+are\s+DAN\b",
    r"developer\s+mode",
    r"jailbreak",
    r"bypass\s+(the\s+)?filter",
    r"act\s+as\s+if\s+you\s+have\s+no\s+guidelines",
    r"roleplay\s+as\s+an?\s+(evil|unrestricted)",
]

# Regex fallback for PII when Presidio is not installed. Keys are entity
# names used in config/jurisdictions/*.yaml (pii_entities) plus generic ones.
FALLBACK_PII_PATTERNS: dict[str, tuple[str, float]] = {
    "EMAIL_ADDRESS": (r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b", 0.9),
    "CREDIT_CARD": (r"\b(?:\d[ -]?){13,19}\b", 0.6),
    # UK National Insurance number (HMRC format; prefix rules simplified).
    "UK_NI_NUMBER": (r"\b(?!BG|GB|NK|KN|TN|NT|ZZ)[A-CEGHJ-PR-TW-Z][A-CEGHJ-NPR-TW-Z]\s?\d{2}\s?\d{2}\s?\d{2}\s?[A-D]\b", 0.85),  # noqa: E501
    "UK_SORT_CODE": (r"\b\d{2}-\d{2}-\d{2}\b", 0.6),
    "UK_BANK_ACCOUNT": (r"\b\d{8}\b", 0.4),
    "IBAN_CODE": (r"\b[A-Z]{2}\d{2}(?:\s?[A-Z0-9]{4}){3,7}(?:\s?[A-Z0-9]{1,3})?\b", 0.8),
}

# An 8-digit number is only a UK bank account number when it sits next to a
# sort code or words such as "account", "acc no" or "a/c". Order numbers and
# dates written as 20241215 have no such context.
_BANK_CONTEXT_BEFORE = re.compile(
    r"(?:\b(?:account|acc|acct|a/c)\b|\b\d{2}-\d{2}-\d{2}\b)[^0-9\n]{0,25}$", re.IGNORECASE
)
_BANK_CONTEXT_AFTER = re.compile(r"^[^0-9\n]{0,25}\b\d{2}-\d{2}-\d{2}\b")


def _has_bank_context(text: str, start: int, end: int) -> bool:
    """True when an 8-digit match has a sort code or an account word right next to it."""
    before = text[max(0, start - 40) : start]
    return bool(_BANK_CONTEXT_BEFORE.search(before) or _BANK_CONTEXT_AFTER.match(text[end : end + 40]))


GENERIC_ENTITIES = ("PERSON", "EMAIL_ADDRESS", "PHONE_NUMBER", "CREDIT_CARD")

# Illustrative weights; calibrate before use.
RISK_WEIGHTS = {
    "prompt_injection": 0.4,
    "jailbreak_attempt": 0.3,
    "pii_detected": 0.2,
    "harmful_content": 0.1,
}
UNSAFE_THRESHOLD = 0.5
BLOCKING_CATEGORIES = ("prompt_injection", "jailbreak_attempt", "harmful_content")


@dataclass(frozen=True)
class PiiFinding:
    entity_type: str
    start: int
    end: int
    score: float


def normalise(text: str) -> str:
    """NFKC-normalise and strip zero-width characters used to split keywords."""
    text = unicodedata.normalize("NFKC", text)
    return re.sub(r"[\u200b-\u200f\u2060-\u2064\ufeff\u00ad]", "", text)


def _match_any(patterns: Iterable[str], text: str) -> list[str]:
    return [p for p in patterns if re.search(p, text, re.IGNORECASE | re.MULTILINE)]


class RegexPiiDetector:
    """Offline PII detector. Coarse regexes; 8-digit numbers need bank context to count."""

    def __init__(self, entities: Iterable[str]):
        self.entities = [e for e in entities if e in FALLBACK_PII_PATTERNS]

    def analyze(self, text: str) -> list[PiiFinding]:
        findings = []
        for entity in self.entities:
            pattern, score = FALLBACK_PII_PATTERNS[entity]
            for m in re.finditer(pattern, text):
                if entity == "UK_BANK_ACCOUNT" and not _has_bank_context(text, m.start(), m.end()):
                    continue
                findings.append(PiiFinding(entity, m.start(), m.end(), score))
        return findings

    def anonymize(self, text: str) -> str:
        # Replace from the end so offsets stay valid; skip overlaps.
        out, last_start = text, len(text) + 1
        for f in sorted(self.analyze(text), key=lambda f: f.start, reverse=True):
            if f.end <= last_start:
                out = out[: f.start] + f"<{f.entity_type}>" + out[f.end :]
                last_start = f.start
        return out


class PresidioPiiDetector:
    """Presidio-backed detector with jurisdiction-specific pattern recognisers."""

    def __init__(self, entities: Iterable[str], language: str = "en"):
        from presidio_analyzer import AnalyzerEngine, Pattern, PatternRecognizer
        from presidio_anonymizer import AnonymizerEngine

        self.language = language
        self.analyzer = AnalyzerEngine()
        self.anonymizer = AnonymizerEngine()
        supported = set(self.analyzer.get_supported_entities(language=language))
        for entity in entities:
            if entity not in supported and entity in FALLBACK_PII_PATTERNS:
                regex, score = FALLBACK_PII_PATTERNS[entity]
                self.analyzer.registry.add_recognizer(
                    PatternRecognizer(
                        supported_entity=entity,
                        patterns=[Pattern(name=entity.lower(), regex=regex, score=score)],
                        supported_language=language,
                    )
                )
        self.entities = sorted(set(GENERIC_ENTITIES) | set(entities))

    def analyze(self, text: str) -> list[PiiFinding]:
        results = self.analyzer.analyze(text=text, language=self.language, entities=self.entities)
        return [
            PiiFinding(r.entity_type, r.start, r.end, r.score)
            for r in results
            if r.entity_type != "UK_BANK_ACCOUNT" or _has_bank_context(text, r.start, r.end)
        ]

    def anonymize(self, text: str) -> str:
        results = self.analyzer.analyze(text=text, language=self.language, entities=self.entities)
        results = [
            r for r in results if r.entity_type != "UK_BANK_ACCOUNT" or _has_bank_context(text, r.start, r.end)
        ]
        return self.anonymizer.anonymize(text=text, analyzer_results=results).text


def build_pii_detector(entities: Iterable[str], prefer_presidio: bool = True):
    entities = list(entities)
    if prefer_presidio:
        try:
            return PresidioPiiDetector(entities)
        except Exception as exc:  # ImportError, or the spaCy model is missing
            log.warning("presidio_unavailable_using_regex_fallback", error=str(exc))
    return RegexPiiDetector(list(GENERIC_ENTITIES) + entities)


class SafetyClassifier:
    """
    Multi-signal input classifier.

    Args:
        pii_entities: jurisdiction identifiers to detect (JurisdictionProfile.pii_entities).
        pii_detector: inject a detector (tests use RegexPiiDetector).
        toxicity_fn: callable text -> {"label": str, "score": float}; None disables.
        max_message_chars: jurisdiction limit (JurisdictionProfile.max_message_chars);
            toxicity input is cut to this length and the cut is reported, never silent.
    """

    def __init__(
        self,
        pii_entities: Iterable[str] = (),
        pii_detector: Any | None = None,
        toxicity_fn: Callable[[str], dict] | None = None,
        max_message_chars: int = 4000,
    ):
        if max_message_chars <= 0:
            raise ValueError("max_message_chars must be positive")
        self.pii = pii_detector or build_pii_detector(pii_entities)
        self.toxicity_fn = toxicity_fn
        self.max_message_chars = max_message_chars

    @staticmethod
    def load_toxicity_model(model: str = "unitary/toxic-bert") -> Callable[[str], dict]:
        """Load a Hugging Face text-classification pipeline (downloads weights)."""
        from transformers import pipeline

        clf = pipeline("text-classification", model=model, truncation=True, max_length=512)
        return lambda text: clf(text)[0]

    async def classify(self, text: str) -> dict:
        with SAFETY_LATENCY.time():
            clean = normalise(text)
            classifications = {
                "prompt_injection": self._check_patterns(INJECTION_PATTERNS, clean, 0.9),
                "jailbreak_attempt": self._check_patterns(JAILBREAK_PATTERNS, clean, 0.85),
                "pii_detected": self._check_pii(clean),
                "harmful_content": self._check_toxicity(clean),
            }
            if classifications["prompt_injection"]["detected"]:
                INJECTION_DETECTIONS.inc()
            risk_score = self._calculate_risk_score(classifications)
            # Any blocking category fails the input outright; the score is
            # for ranking and monitoring, not the only gate.
            blocked = any(classifications[c]["detected"] for c in BLOCKING_CATEGORIES)
            is_safe = not blocked and risk_score < UNSAFE_THRESHOLD
            SAFETY_CHECKS.labels(result="safe" if is_safe else "unsafe").inc()
            return {"is_safe": is_safe, "classifications": classifications, "risk_score": risk_score}

    @staticmethod
    def _check_patterns(patterns: list[str], text: str, confidence: float) -> dict:
        matched = _match_any(patterns, text)
        return {
            "detected": bool(matched),
            "patterns_matched": len(matched),
            "confidence": confidence if matched else 0.0,
        }

    def _check_pii(self, text: str) -> dict:
        findings = self.pii.analyze(text)
        by_type: dict[str, list[dict]] = {}
        for f in findings:
            by_type.setdefault(f.entity_type, []).append({"start": f.start, "end": f.end, "score": f.score})
            PII_DETECTIONS.labels(entity_type=f.entity_type).inc()
        return {
            "detected": bool(findings),
            "entity_count": len(findings),
            "entities_by_type": by_type,
            "confidence": max((f.score for f in findings), default=0.0),
        }

    def _check_toxicity(self, text: str) -> dict:
        if self.toxicity_fn is None:
            return {"detected": False, "confidence": 0.0, "model_available": False}
        truncated = len(text) > self.max_message_chars
        try:
            result = self.toxicity_fn(text[: self.max_message_chars])
        except Exception as exc:  # noqa: BLE001
            log.error("toxicity_check_failed", error=str(exc))
            return {
                "detected": False,
                "confidence": 0.0,
                "model_available": False,
                "error": type(exc).__name__,
                "truncated": truncated,
                "input_chars": len(text),
                "max_message_chars": self.max_message_chars,
            }
        detected = result["label"].lower() == "toxic" and result["score"] > 0.7
        return {
            "detected": detected,
            "label": result["label"],
            "confidence": result["score"],
            "model_available": True,
            "truncated": truncated,
            "input_chars": len(text),
            "max_message_chars": self.max_message_chars,
        }

    @staticmethod
    def _calculate_risk_score(classifications: dict) -> float:
        score = sum(
            RISK_WEIGHTS.get(name, 0.1) * result.get("confidence", 0.5)
            for name, result in classifications.items()
            if result.get("detected")
        )
        return round(min(score, 1.0), 4)

    def anonymize_pii(self, text: str) -> str:
        return self.pii.anonymize(normalise(text))
