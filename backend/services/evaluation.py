"""Run orchestration: execute (variant × model × test_case) matrix and persist results.

Algorithm:
1. Load task, variants, test_cases for the run
2. For each (variant, model, test_case):
     a. Render template with input/context/extra metadata
     b. Call Claude (primary attempt → record raw_output, tokens, latency)
     c. Compute per-result scores: accuracy, brier, token_cost, latency
     d. If consistency_k > 1: spawn k-1 extra calls, store outputs as JSON array
     e. Compute semantic_consistency over all k outputs
3. Aggregate Scorecard per (variant, model)
4. Detect regression vs previous completed run for the same task
5. Publish SSE events at every step
"""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from backend.config import settings
from backend.models import (
    PromptVariant,
    Run,
    RunResult,
    RunStatus,
    Scorecard,
    Task,
)
from backend.models import TestCase as TestCaseModel
from backend.services import anthropic_client, deepeval_runner, metrics, ragas_runner
from backend.services import template_engine as te
from backend.services.deepeval_runner import DeepEvalCase
from backend.services.ragas_runner import RagasCase
from backend.tasks import event_bus


@dataclass
class RunRequest:
    run_id: int
    task_id: int
    models: list[str]
    variant_ids: list[int]
    test_case_ids: list[int]
    consistency_k: int


async def execute_run(
    request: RunRequest,
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    """Execute a complete run. Handles cancellation, errors, SSE events."""
    cancel = event_bus.cancel_event(request.run_id)
    semaphore = asyncio.Semaphore(settings.max_concurrency)

    async with session_factory() as session:
        run = await session.get(Run, request.run_id)
        if run is None:
            return
        run.status = RunStatus.RUNNING
        await session.commit()

    await event_bus.publish(
        request.run_id, {"event": "started", "run_id": request.run_id}
    )

    try:
        async with session_factory() as session:
            task = await session.get(Task, request.task_id)
            eval_criteria = (task.eval_criteria if task else []) or []
            variants_result = await session.execute(
                select(PromptVariant).where(PromptVariant.id.in_(request.variant_ids))
            )
            variants = list(variants_result.scalars().all())
            tcs_result = await session.execute(
                select(TestCaseModel).where(TestCaseModel.id.in_(request.test_case_ids))
            )
            test_cases = list(tcs_result.scalars().all())

        total = len(variants) * len(request.models) * len(test_cases)
        if total == 0:
            await _finalize_run(
                session_factory, request.run_id, RunStatus.FAILED, "Nothing to run"
            )
            return

        completed = 0
        # Group results per (variant_id, model) so we can aggregate scorecards
        scorecard_buckets: dict[tuple[int, str], list[dict]] = {}

        for variant in variants:
            for model in request.models:
                for tc in test_cases:
                    if cancel.is_set():
                        await _finalize_run(
                            session_factory, request.run_id, RunStatus.CANCELLED
                        )
                        return

                    per_result = await _execute_single(
                        request.run_id,
                        variant,
                        model,
                        tc,
                        request.consistency_k,
                        semaphore,
                        session_factory,
                    )
                    scorecard_buckets.setdefault((variant.id, model), []).append(
                        per_result
                    )
                    completed += 1
                    await event_bus.publish(
                        request.run_id,
                        {
                            "event": "progress",
                            "completed": completed,
                            "total": total,
                            "current": {
                                "variant": variant.name,
                                "model": model,
                                "test_case_id": tc.id,
                            },
                        },
                    )

                # Variant × model done — write scorecard
                bucket = scorecard_buckets[(variant.id, model)]
                await _write_scorecard(
                    session_factory,
                    request.run_id,
                    variant.id,
                    model,
                    bucket,
                    eval_criteria,
                )
                await event_bus.publish(
                    request.run_id,
                    {
                        "event": "scorecard_ready",
                        "variant_id": variant.id,
                        "model": model,
                    },
                )
                if cancel.is_set():
                    await _finalize_run(session_factory, request.run_id, RunStatus.CANCELLED)
                    return

        await _finalize_run(session_factory, request.run_id, RunStatus.COMPLETED)
        await event_bus.publish(
            request.run_id, {"event": "completed", "run_id": request.run_id}
        )
    except Exception as exc:  # noqa: BLE001
        await _finalize_run(
            session_factory, request.run_id, RunStatus.FAILED, str(exc)
        )
        await event_bus.publish(
            request.run_id, {"event": "error", "message": str(exc)}
        )
    finally:
        event_bus.cleanup(request.run_id)


async def _execute_single(
    run_id: int,
    variant: PromptVariant,
    model: str,
    tc: TestCaseModel,
    consistency_k: int,
    semaphore: asyncio.Semaphore,
    session_factory: async_sessionmaker[AsyncSession],
) -> dict:
    """Run one (variant, model, test_case), persist a RunResult, return scores dict."""
    template_vars = {
        "input": tc.input,
        "expected_output": tc.expected_output,
        "context": tc.context or "",
        **(tc.extra_metadata or {}),
    }
    user_prompt = te.render(variant.template_text, template_vars)

    client = anthropic_client.get_client()

    async def _call() -> "anthropic_client.LLMResponse":
        async with semaphore:
            return await client.complete(
                model=model,
                system=None,
                user=user_prompt,
                max_tokens=1024,
                cache_system=True,
            )

    primary = await _call()

    extra_outputs: list[str] = []
    if consistency_k > 1:
        extras = await asyncio.gather(*[_call() for _ in range(consistency_k - 1)])
        extra_outputs = [r.text for r in extras]

    all_outputs = [primary.text, *extra_outputs]
    accuracy = await metrics.accuracy(primary.text, tc.expected_output)
    brier = metrics.brier_score(primary.text, tc.expected_output)
    cost = metrics.token_cost_usd(model, primary.input_tokens, primary.output_tokens)
    consistency = (
        await metrics.semantic_consistency(all_outputs)
        if consistency_k > 1
        else None
    )
    scores_dict = {
        "accuracy": accuracy,
        "brier": brier,
        "token_cost_usd": cost,
        "semantic_consistency": consistency,
        "latency_ms": primary.latency_ms,
        "_case": DeepEvalCase(
            input=tc.input,
            output=primary.text,
            expected_output=tc.expected_output,
            context=tc.context,
        ),
        "_ragas_case": RagasCase(
            input=tc.input,
            output=primary.text,
            expected_output=tc.expected_output,
            retrieval_context=tc.retrieval_context,
        ),
    }

    async with session_factory() as session:
        rr = RunResult(
            run_id=run_id,
            variant_id=variant.id,
            test_case_id=tc.id,
            model=model,
            raw_output=primary.text,
            consistency_outputs=extra_outputs or None,
            input_tokens=primary.input_tokens,
            output_tokens=primary.output_tokens,
            latency_ms=primary.latency_ms,
            scores={k: v for k, v in scores_dict.items() if not k.startswith("_")},
        )
        session.add(rr)
        await session.commit()

    return scores_dict


async def _write_scorecard(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: int,
    variant_id: int,
    model: str,
    per_result: list[dict],
    eval_criteria: list[dict],
) -> None:
    agg = metrics.aggregate(per_result)
    cases = [r["_case"] for r in per_result if r.get("_case") is not None]
    try:
        de = await deepeval_runner.get_runner().evaluate(
            cases, criteria=eval_criteria, model=model
        )
    except Exception:
        de = deepeval_runner.DeepEvalScores()
    rcases = [r["_ragas_case"] for r in per_result if r.get("_ragas_case") is not None]
    try:
        rg = await ragas_runner.get_runner().evaluate(rcases)
    except Exception:
        rg = ragas_runner.RagasScores()
    async with session_factory() as session:
        sc = Scorecard(
            run_id=run_id,
            variant_id=variant_id,
            model=model,
            accuracy=agg.accuracy,
            brier_score=agg.brier_score,
            token_cost_usd=agg.token_cost_usd,
            semantic_consistency=agg.semantic_consistency,
            avg_latency_ms=agg.avg_latency_ms,
            deepeval_answer_relevancy=de.answer_relevancy,
            deepeval_faithfulness=de.faithfulness,
            deepeval_hallucination=de.hallucination,
            deepeval_g_eval=de.g_eval or None,
            ragas_faithfulness=rg.faithfulness,
            ragas_answer_relevancy=rg.answer_relevancy,
            ragas_context_precision=rg.context_precision,
            ragas_context_recall=rg.context_recall,
            sample_count=agg.sample_count,
        )
        session.add(sc)
        await session.commit()


async def _finalize_run(
    session_factory: async_sessionmaker[AsyncSession],
    run_id: int,
    status: RunStatus,
    error: str | None = None,
) -> None:
    async with session_factory() as session:
        run = await session.get(Run, run_id)
        if run is None:
            return
        run.status = status
        run.completed_at = datetime.now(timezone.utc)
        if error:
            run.error_message = error
        await session.commit()


# --- Regression detection ---

REGRESSION_THRESHOLD = 0.05  # 5% drop in accuracy


@dataclass
class RegressionInfo:
    detected: bool
    previous_run_id: int | None
    affected: list[dict]  # [{variant_id, model, current, previous, delta}]


async def detect_regression(
    session: AsyncSession, run_id: int
) -> RegressionInfo:
    """Compare scorecards of `run_id` vs the most recent earlier completed run for the same task."""
    run = await session.get(Run, run_id)
    if run is None:
        return RegressionInfo(False, None, [])
    prev_q = await session.execute(
        select(Run)
        .where(
            Run.task_id == run.task_id,
            Run.id != run.id,
            Run.status == RunStatus.COMPLETED,
        )
        .order_by(Run.triggered_at.desc())
        .limit(1)
    )
    prev_run = prev_q.scalar_one_or_none()
    if prev_run is None:
        return RegressionInfo(False, None, [])

    cur = (
        await session.execute(select(Scorecard).where(Scorecard.run_id == run.id))
    ).scalars().all()
    prev = (
        await session.execute(select(Scorecard).where(Scorecard.run_id == prev_run.id))
    ).scalars().all()

    prev_map = {(s.variant_id, s.model): s for s in prev}
    affected: list[dict] = []
    for s in cur:
        prev_s = prev_map.get((s.variant_id, s.model))
        if prev_s is None or prev_s.accuracy is None or s.accuracy is None:
            continue
        delta = s.accuracy - prev_s.accuracy
        if delta <= -REGRESSION_THRESHOLD:
            affected.append(
                {
                    "variant_id": s.variant_id,
                    "model": s.model,
                    "current": s.accuracy,
                    "previous": prev_s.accuracy,
                    "delta": delta,
                }
            )
    return RegressionInfo(
        detected=bool(affected),
        previous_run_id=prev_run.id,
        affected=affected,
    )
