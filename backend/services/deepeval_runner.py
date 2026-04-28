"""deepeval integration: wraps AnswerRelevancy, Faithfulness, Hallucination, and G-Eval.

Pluggable runner so tests can stub it without installing deepeval / hitting Claude.
Real runner lazy-imports deepeval and runs metrics in a thread (deepeval is sync).
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass, field
from typing import Protocol


@dataclass
class DeepEvalCase:
    input: str
    output: str
    expected_output: str | None = None
    context: str | None = None


@dataclass
class DeepEvalScores:
    answer_relevancy: float | None = None
    faithfulness: float | None = None
    hallucination: float | None = None
    g_eval: dict[str, float] = field(default_factory=dict)


class DeepEvalRunner(Protocol):
    async def evaluate(
        self,
        cases: list[DeepEvalCase],
        criteria: list[dict] | None = None,
        model: str = "claude-3-5-haiku-20241022",
    ) -> DeepEvalScores: ...


class RealDeepEvalRunner:
    """Wraps deepeval. Lazy-imports so the package is optional at test time."""

    async def evaluate(
        self,
        cases: list[DeepEvalCase],
        criteria: list[dict] | None = None,
        model: str = "claude-3-5-haiku-20241022",
    ) -> DeepEvalScores:
        if not cases:
            return DeepEvalScores()
        return await asyncio.to_thread(self._evaluate_sync, cases, criteria or [], model)

    def _evaluate_sync(
        self, cases: list[DeepEvalCase], criteria: list[dict], model: str
    ) -> DeepEvalScores:
        from deepeval.metrics import (
            AnswerRelevancyMetric,
            FaithfulnessMetric,
            GEval,
            HallucinationMetric,
        )
        from deepeval.test_case import LLMTestCase, LLMTestCaseParams

        ar = AnswerRelevancyMetric(model=model)
        faith = FaithfulnessMetric(model=model)
        halluc = HallucinationMetric(model=model)
        g_evals = [
            GEval(
                name=c["name"],
                criteria=c["criteria"],
                evaluation_params=[
                    LLMTestCaseParams.INPUT,
                    LLMTestCaseParams.ACTUAL_OUTPUT,
                ],
                model=model,
            )
            for c in criteria
        ]

        ar_scores: list[float] = []
        faith_scores: list[float] = []
        halluc_scores: list[float] = []
        g_eval_scores: dict[str, list[float]] = {c["name"]: [] for c in criteria}

        for case in cases:
            tc = LLMTestCase(
                input=case.input,
                actual_output=case.output,
                expected_output=case.expected_output,
                context=[case.context] if case.context else None,
            )
            try:
                ar.measure(tc)
                ar_scores.append(ar.score)
            except Exception:
                pass
            if case.context:
                try:
                    faith.measure(tc)
                    faith_scores.append(faith.score)
                except Exception:
                    pass
                try:
                    halluc.measure(tc)
                    halluc_scores.append(halluc.score)
                except Exception:
                    pass
            for ge in g_evals:
                try:
                    ge.measure(tc)
                    g_eval_scores[ge.name].append(ge.score)
                except Exception:
                    pass

        def avg(xs: list[float]) -> float | None:
            return sum(xs) / len(xs) if xs else None

        return DeepEvalScores(
            answer_relevancy=avg(ar_scores),
            faithfulness=avg(faith_scores),
            hallucination=avg(halluc_scores),
            g_eval={k: v for k, vs in g_eval_scores.items() if (v := avg(vs)) is not None},
        )


_runner: DeepEvalRunner | None = None


def set_runner(runner: DeepEvalRunner | None) -> None:
    global _runner
    _runner = runner


def get_runner() -> DeepEvalRunner:
    global _runner
    if _runner is None:
        _runner = RealDeepEvalRunner()
    return _runner
