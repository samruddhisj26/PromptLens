"""Tests for deepeval integration: stub runner + end-to-end scorecard wiring."""
import hashlib
from collections.abc import Sequence

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine, AsyncSession

from backend.models import (
    Base,
    PromptVariant,
    Run,
    RunStatus,
    Scorecard,
    Task,
)
from backend.models import TestCase as TestCaseModel
from backend.services import anthropic_client, deepeval_runner, embeddings
from backend.services.anthropic_client import LLMResponse
from backend.services.deepeval_runner import DeepEvalCase, DeepEvalScores
from backend.services.evaluation import RunRequest, execute_run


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


class StubLLM:
    async def complete(self, model, system, user, max_tokens=1024, cache_system=True):
        return LLMResponse(text=f"echo: {user}", input_tokens=5, output_tokens=5, latency_ms=10)


class StubDeepEvalRunner:
    def __init__(self):
        self.calls: list[tuple[list[DeepEvalCase], list[dict], str]] = []

    async def evaluate(self, cases, criteria=None, model="x"):
        self.calls.append((list(cases), list(criteria or []), model))
        return DeepEvalScores(
            answer_relevancy=0.9,
            faithfulness=0.85 if any(c.context for c in cases) else None,
            hallucination=0.05 if any(c.context for c in cases) else None,
            g_eval={c["name"]: 0.7 for c in (criteria or [])},
        )


@pytest_asyncio.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    yield SessionLocal
    await engine.dispose()


@pytest.fixture(autouse=True)
def stub_encoder():
    embeddings.set_encoder(_stub_encode)
    yield
    embeddings.set_encoder(None)


@pytest.fixture(autouse=True)
def stub_llm():
    anthropic_client.set_client(StubLLM())
    yield
    anthropic_client.set_client(None)


@pytest.fixture
def stub_deepeval():
    runner = StubDeepEvalRunner()
    deepeval_runner.set_runner(runner)
    yield runner
    deepeval_runner.set_runner(None)


# --- unit tests for the runner ---

def test_real_runner_returns_empty_for_no_cases():
    runner = deepeval_runner.RealDeepEvalRunner()
    import asyncio
    result = asyncio.run(runner.evaluate([], criteria=[]))
    assert result.answer_relevancy is None
    assert result.g_eval == {}


def test_set_runner_swaps_singleton():
    sentinel = StubDeepEvalRunner()
    deepeval_runner.set_runner(sentinel)
    assert deepeval_runner.get_runner() is sentinel
    deepeval_runner.set_runner(None)


# --- integration: scorecard gets deepeval fields populated ---

async def _seed(SessionLocal, criteria=None):
    async with SessionLocal() as s:
        task = Task(
            name="t",
            model_list=["claude-3-5-haiku-20241022"],
            eval_criteria=criteria or [],
        )
        s.add(task)
        await s.flush()
        v = PromptVariant(task_id=task.id, name="v0", template_text="Q: {{input}}")
        s.add(v)
        tcs = [
            TestCaseModel(
                task_id=task.id,
                input=f"Q{i}",
                expected_output=f"echo: Q: Q{i}",
                context="some context" if i == 0 else None,
            )
            for i in range(2)
        ]
        for tc in tcs:
            s.add(tc)
        await s.flush()
        await s.commit()
        return task.id, [v.id], [tc.id for tc in tcs]


async def test_deepeval_metrics_written_to_scorecard(db, stub_deepeval):
    criteria = [{"name": "Conciseness", "criteria": "Is it concise?"}]
    task_id, variant_ids, tc_ids = await _seed(db, criteria=criteria)

    async with db() as s:
        run = Run(task_id=task_id, status=RunStatus.PENDING)
        s.add(run)
        await s.commit()
        run_id = run.id

    await execute_run(
        RunRequest(
            run_id=run_id,
            task_id=task_id,
            models=["claude-3-5-haiku-20241022"],
            variant_ids=variant_ids,
            test_case_ids=tc_ids,
            consistency_k=1,
        ),
        db,
    )

    assert len(stub_deepeval.calls) == 1
    cases, used_criteria, _model = stub_deepeval.calls[0]
    assert len(cases) == 2
    assert any(c.context for c in cases)
    assert used_criteria == criteria

    async with db() as s:
        sc = (await s.execute(select(Scorecard).where(Scorecard.run_id == run_id))).scalar_one()
        assert sc.deepeval_answer_relevancy == 0.9
        assert sc.deepeval_faithfulness == 0.85
        assert sc.deepeval_hallucination == 0.05
        assert sc.deepeval_g_eval == {"Conciseness": 0.7}


async def test_deepeval_failure_does_not_break_run(db):
    class BoomRunner:
        async def evaluate(self, cases, criteria=None, model="x"):
            raise RuntimeError("deepeval down")

    deepeval_runner.set_runner(BoomRunner())
    try:
        task_id, variant_ids, tc_ids = await _seed(db)
        async with db() as s:
            run = Run(task_id=task_id, status=RunStatus.PENDING)
            s.add(run)
            await s.commit()
            run_id = run.id
        await execute_run(
            RunRequest(
                run_id=run_id,
                task_id=task_id,
                models=["claude-3-5-haiku-20241022"],
                variant_ids=variant_ids,
                test_case_ids=tc_ids,
                consistency_k=1,
            ),
            db,
        )
        async with db() as s:
            run = await s.get(Run, run_id)
            assert run.status == RunStatus.COMPLETED
            sc = (await s.execute(select(Scorecard).where(Scorecard.run_id == run_id))).scalar_one()
            assert sc.deepeval_answer_relevancy is None
            assert sc.accuracy is not None
    finally:
        deepeval_runner.set_runner(None)
