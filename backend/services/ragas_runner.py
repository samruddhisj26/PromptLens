"""RAGAs integration: faithfulness, answer relevancy, context precision/recall.

Activates only when at least one case has a non-empty retrieval_context.
Pluggable runner so tests don't need ragas/datasets installed.
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import Protocol


@dataclass
class RagasCase:
    input: str
    output: str
    expected_output: str | None
    retrieval_context: list[str] | None


@dataclass
class RagasScores:
    faithfulness: float | None = None
    answer_relevancy: float | None = None
    context_precision: float | None = None
    context_recall: float | None = None


class RagasRunner(Protocol):
    async def evaluate(self, cases: list[RagasCase]) -> RagasScores: ...


class RealRagasRunner:
    async def evaluate(self, cases: list[RagasCase]) -> RagasScores:
        active = [c for c in cases if c.retrieval_context]
        if not active:
            return RagasScores()
        return await asyncio.to_thread(self._evaluate_sync, active)

    def _evaluate_sync(self, cases: list[RagasCase]) -> RagasScores:
        from datasets import Dataset
        from ragas import evaluate
        from ragas.metrics import (
            answer_relevancy,
            context_precision,
            context_recall,
            faithfulness,
        )

        ds = Dataset.from_dict(
            {
                "question": [c.input for c in cases],
                "answer": [c.output for c in cases],
                "contexts": [c.retrieval_context for c in cases],
                "ground_truth": [c.expected_output or "" for c in cases],
            }
        )
        result = evaluate(
            ds,
            metrics=[faithfulness, answer_relevancy, context_precision, context_recall],
        )
        d = result.to_pandas().mean(numeric_only=True).to_dict()
        return RagasScores(
            faithfulness=d.get("faithfulness"),
            answer_relevancy=d.get("answer_relevancy"),
            context_precision=d.get("context_precision"),
            context_recall=d.get("context_recall"),
        )


_runner: RagasRunner | None = None


def set_runner(runner: RagasRunner | None) -> None:
    global _runner
    _runner = runner


def get_runner() -> RagasRunner:
    global _runner
    if _runner is None:
        _runner = RealRagasRunner()
    return _runner
