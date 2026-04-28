import hashlib
from collections.abc import Sequence

import pytest

from backend.services import embeddings, metrics


def _stub_encode(texts: Sequence[str]) -> list[list[float]]:
    DIM = 64
    out: list[list[float]] = []
    for t in texts:
        vec = [0.0] * DIM
        for tok in t.lower().split():
            idx = int(hashlib.md5(tok.encode()).hexdigest(), 16) % DIM
            vec[idx] += 1.0
        norm = sum(x * x for x in vec) ** 0.5
        if norm > 0:
            vec = [x / norm for x in vec]
        out.append(vec)
    return out


@pytest.fixture(autouse=True)
def stub_encoder():
    embeddings.set_encoder(_stub_encode)
    yield
    embeddings.set_encoder(None)


# --- Brier ---

class TestBrierFormat:
    def test_parses_valid(self):
        b = metrics.parse_brier_format("positive:0.9")
        assert b.label == "positive"
        assert b.confidence == 0.9

    def test_handles_whitespace(self):
        b = metrics.parse_brier_format("  yes : 0.5 ")
        assert b.label == "yes"
        assert b.confidence == 0.5

    def test_returns_none_for_plain_text(self):
        assert metrics.parse_brier_format("just an answer") is None

    def test_rejects_out_of_range_confidence(self):
        assert metrics.parse_brier_format("x:1.5") is None
        assert metrics.parse_brier_format("x:-0.1") is None


class TestBrierScore:
    def test_perfect_match_full_confidence(self):
        # Predicted "yes" with 1.0 confidence, expected "yes:1.0" → Brier = 0
        assert metrics.brier_score("yes:1.0", "yes:1.0") == 0.0

    def test_wrong_with_high_confidence(self):
        # Predicted "no" with 1.0 confidence, expected "yes:1.0" → Brier = 1.0
        assert metrics.brier_score("no:1.0", "yes:1.0") == 1.0

    def test_partial_confidence(self):
        # Predicted "yes" with 0.8, correct → Brier = (0.8 − 1)² = 0.04
        assert metrics.brier_score("yes:0.8", "yes:1.0") == pytest.approx(0.04)

    def test_returns_none_when_not_brier_format(self):
        assert metrics.brier_score("free text", "expected") is None

    def test_case_insensitive_label_match(self):
        assert metrics.brier_score("YES:0.9", "yes:1.0") == pytest.approx(0.01)


# --- Accuracy ---

class TestAccuracy:
    async def test_exact_match_is_one(self):
        assert await metrics.accuracy("Paris", "Paris") == 1.0

    async def test_case_insensitive_exact(self):
        assert await metrics.accuracy("paris", "PARIS") == 1.0

    async def test_disjoint_words_low(self):
        score = await metrics.accuracy("alpha beta", "gamma delta")
        assert 0.0 <= score < 0.5

    async def test_none_returns_zero(self):
        assert await metrics.accuracy(None, "x") == 0.0


# --- Token cost ---

def test_token_cost_uses_pricing():
    cost = metrics.token_cost_usd("claude-3-5-sonnet-20241022", 1_000_000, 1_000_000)
    assert cost == pytest.approx(18.0)


# --- Semantic consistency ---

class TestSemanticConsistency:
    async def test_identical_outputs_score_one(self):
        score = await metrics.semantic_consistency(["x y z", "x y z", "x y z"])
        assert score == pytest.approx(1.0)

    async def test_single_output_returns_one(self):
        assert await metrics.semantic_consistency(["only one"]) == 1.0

    async def test_diverse_outputs_lower(self):
        same = await metrics.semantic_consistency(["a b", "a b"])
        diff = await metrics.semantic_consistency(["a b", "p q"])
        assert diff < same


# --- Aggregation ---

class TestAggregate:
    def test_empty_returns_zeroed(self):
        agg = metrics.aggregate([])
        assert agg.sample_count == 0
        assert agg.accuracy is None
        assert agg.token_cost_usd == 0.0

    def test_averages_accuracy(self):
        results = [
            {"accuracy": 1.0, "token_cost_usd": 0.001, "latency_ms": 100},
            {"accuracy": 0.5, "token_cost_usd": 0.002, "latency_ms": 200},
        ]
        agg = metrics.aggregate(results)
        assert agg.accuracy == pytest.approx(0.75)
        assert agg.avg_latency_ms == 150
        assert agg.token_cost_usd == pytest.approx(0.003)
        assert agg.sample_count == 2

    def test_brier_skips_nones(self):
        results = [
            {"accuracy": 1.0, "brier": None, "token_cost_usd": 0.0},
            {"accuracy": 1.0, "brier": 0.04, "token_cost_usd": 0.0},
            {"accuracy": 1.0, "brier": 0.16, "token_cost_usd": 0.0},
        ]
        agg = metrics.aggregate(results)
        assert agg.brier_score == pytest.approx(0.10)

    def test_all_brier_none_returns_none(self):
        results = [{"accuracy": 1.0, "brier": None, "token_cost_usd": 0.0}]
        agg = metrics.aggregate(results)
        assert agg.brier_score is None
