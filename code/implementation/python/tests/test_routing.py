import pytest

from routing.router import Complexity, ModelRouter, ModelTier, QualityGate


@pytest.fixture
def router():
    return ModelRouter(tiers={
        Complexity.SIMPLE: ModelTier("small", 300, 0.1, 0.2),
        Complexity.MEDIUM: ModelTier("medium", 800),
        Complexity.COMPLEX: ModelTier("large", 1500),
    })


@pytest.mark.parametrize("query", ["What is my balance?", "thanks", "Hi"])
def test_routine_queries_go_to_small_model(router, query):
    assert router.route(query)["selected_model"] == "small"


def test_substring_does_not_trigger_simple_pattern(router):
    # "hi" inside "this" or "no" inside "know" must not count as a greeting.
    decision = router.route("Can you explain this and compare it with what I know about ISAs?")
    assert decision["complexity"] == "complex"


def test_reasoning_lists_signals(router):
    decision = router.route("Explain the difference between a fixed and variable mortgage")
    assert "explain" in decision["reasoning"]


def test_long_context_raises_complexity(router):
    docs = [{"content": "x"} for _ in range(6)]
    history = [{"content": "y"} for _ in range(6)]
    assert router.route("why?", {"retrieved_docs": docs, "history": history})["complexity"] == "complex"


def test_tools_requirement_upgrades_tier():
    r = ModelRouter(tiers={
        Complexity.SIMPLE: ModelTier("tiny-no-tools", 100, supports_tools=False),
        Complexity.MEDIUM: ModelTier("medium", 800),
        Complexity.COMPLEX: ModelTier("large", 1500),
    })
    assert r.route("hello", require_tools=True)["selected_model"] == "medium"


def test_cost_estimate_only_when_prices_configured(router):
    assert router.estimate_cost(1000, 1000, Complexity.SIMPLE) == pytest.approx(0.3)
    assert router.estimate_cost(1000, 1000, Complexity.MEDIUM) is None


def test_quality_gate_upgrades_poor_answer():
    gate = QualityGate()
    assert gate.should_upgrade({"content": "I don't know", "finish_reason": "length"}, "simple")
    assert not gate.should_upgrade({"content": "x" * 80, "finish_reason": "stop"}, "simple")
    assert not gate.should_upgrade({"content": "", "finish_reason": "length"}, "complex")
    assert gate.get_upgrade_complexity("simple") == "medium"


# Regression test for #145: a refusal or an "I don't know" that otherwise
# passes `not_empty`, `completed` and (sometimes) `adequate_length` scores
# exactly the 0.7 default threshold. A `>=` boundary check let it through
# unescalated even though it is a refusal; it must always fail the gate.
@pytest.mark.parametrize("content", ["I cannot help with that.", "I don't know"])
def test_refusal_or_unknown_at_threshold_boundary_fails_gate(content):
    gate = QualityGate()
    answer = {"content": content, "finish_reason": "stop"}
    assessment = gate.assess_quality(answer)
    assert assessment["score"] == pytest.approx(0.7)  # meets the threshold on points alone
    assert not assessment["passed"]
    assert gate.should_upgrade(answer, "simple")
