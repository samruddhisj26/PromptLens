"""Core metric computations: accuracy, Brier score, token cost, semantic consistency."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Sequence

from backend.services import embeddings, pricing

_BRIER_RE = re.compile(r"^\s*(?P<label>.+?)\s*:\s*(?P<conf>[01](?:\.\d+)?)\s*$")


@dataclass
class BrierParse:
    label: str
    confidence: float


def parse_brier_format(text: str) -> BrierParse | None:
    """Parse 'label:0.9' format. Returns None if not in this format."""
    if text is None:
        return None
    m = _BRIER_RE.match(text)
    if not m:
        return None
    try:
        conf = float(m.group("conf"))
    except ValueError:
        return None
    if not (0.0 <= conf <= 1.0):
        return None
    return BrierParse(label=m.group("label").strip(), confidence=conf)


def brier_score(actual: str, expected: str) -> float | None:
    """Brier = (confidence − correct)². Returns None if either side isn't label:confidence."""
    a = parse_brier_format(actual)
    e = parse_brier_format(expected)
    if a is None or e is None:
        return None
    correct = 1.0 if a.label.lower() == e.label.lower() else 0.0
    return (a.confidence - correct) ** 2


async def accuracy(actual: str, expected: str) -> float:
    """Semantic accuracy: 1.0 on exact match (case-insensitive trim) else cosine similarity."""
    if actual is None or expected is None:
        return 0.0
    if actual.strip().lower() == expected.strip().lower():
        return 1.0
    sim = await embeddings.cosine_sim(actual, expected)
    return max(0.0, sim)


def token_cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    return pricing.cost_usd(model, input_tokens, output_tokens)


async def semantic_consistency(outputs: Sequence[str]) -> float:
    """Average pairwise cosine similarity across K outputs of the same prompt."""
    return await embeddings.avg_pairwise_cosine([o for o in outputs if o])


@dataclass
class ScorecardAggregate:
    accuracy: float | None
    brier_score: float | None
    token_cost_usd: float
    semantic_consistency: float | None
    avg_latency_ms: float | None
    sample_count: int


def aggregate(per_result: list[dict]) -> ScorecardAggregate:
    """Aggregate per-RunResult score dicts into a Scorecard.

    Each item: {accuracy, brier, token_cost_usd, semantic_consistency, latency_ms}
    Brier averaged only over non-null entries; same for consistency.
    """
    if not per_result:
        return ScorecardAggregate(None, None, 0.0, None, None, 0)

    def _avg(key: str) -> float | None:
        vals = [r[key] for r in per_result if r.get(key) is not None]
        return sum(vals) / len(vals) if vals else None

    return ScorecardAggregate(
        accuracy=_avg("accuracy"),
        brier_score=_avg("brier"),
        token_cost_usd=sum(r.get("token_cost_usd", 0.0) or 0.0 for r in per_result),
        semantic_consistency=_avg("semantic_consistency"),
        avg_latency_ms=_avg("latency_ms"),
        sample_count=len(per_result),
    )
