"""Shared fixtures. Every test runs offline: no API keys, no model downloads."""

import os

import pytest

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

from governance.jurisdiction import load_jurisdiction  # noqa: E402
from safety.classifier import RegexPiiDetector, SafetyClassifier  # noqa: E402


@pytest.fixture(scope="session")
def uk():
    return load_jurisdiction("uk")


@pytest.fixture
def classifier(uk):
    return SafetyClassifier(
        pii_detector=RegexPiiDetector(["EMAIL_ADDRESS", *uk.pii_entities]),
        max_message_chars=uk.max_message_chars,
    )
