"""Tests for RAGAs integration: stub runner + scorecard wiring."""
import asyncio
import hashlib
from collections.abc import Sequence

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.models import Base, PromptVariant, Run, RunStatus, Scorecard, Task
from backend.models import TestCase as TestCaseModel
from backend.services import anthropic_client, embeddings, ragas_runner
from backend.services.anthropic_client import LLMResponse
from backend.services.ragas_runner import RagasCase, RagasScores
from backend.services.evaluation import RunRequest, execute_run


def _stub_encode(texts: Sequence[str]) -> list[list[float]]:
    DIM = 64
    out: list[list[float]] = []
    for t in texts:
        v = [0.0] * DIM
        for tok in t.lower().split():
            v[int(hashlib.md5(tok.encode()).hexdigest(), 16) % DIM] += 1.0
        n = sum(x * x for x in v) ** 0.5
        out.append([x / n for x in v] if n else v)
    return out


class StubLLM:
    async def complete(self, model, system, user, max_tokens=1024, cache_system=True):
        return LLMResponse(text=f"echo: {user}", input_tokens=5, output_tokens=5, latency_ms=10)


class StubRagasRunner:
    def __init__(self):
        self.received: list[RagasCase] = []

    async def evaluate(self, cases):
        self.received = list(cases)
        if not any(c.retrieval_context for c in cases):
            return RagasScores()
        return RagasScores(
            faithfulness=0.9,
            answer_relevancy=0.8,
            context_precision=0.7,
            context_recall=0.6,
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
def stub_ragas():
    runner = StubRagasRunner()
    ragas_runner.set_runner(runner)
    yield runner
    ragas_runner.set_runner(None)


def test_real_runner_returns_empty_when_no_retrieval_context():
    cases = [RagasCase(input="q", output="a", expected_output="a", retrieval_context=None)]
    result = asyncio.run(ragas_runner.RealRagasRunner().evaluate(cases))
    assert result == RagasScores()


async def _seed(SessionLocal, with_rc: bool):
    async with SessionLocal() as s:
        task = Task(name="t", model_list=["claude-3-5-haiku-20241022"])
        s.add(task)
        await s.flush()
        v = PromptVariant(task_id=task.id, name="v0", template_text="Q: {{input}}")
        s.add(v)
        tcs = [
            TestCaseModel(
                task_id=task.id,
                input=f"Q{i}",
                expected_output=f"echo: Q: Q{i}",
                retrieval_context=["chunk-a", "chunk-b"] if with_rc else None,
            )
            for i in range(2)
        ]
        for tc in tcs:
            s.add(tc)
        await s.flush()
        await s.commit()
        return task.id, [v.id], [tc.id for tc in tcs]


async def _run_once(db, task_id, variant_ids, tc_ids):
    async with db() as s:
        run = Run(task_id=task_id, status=RunStatus.PENDING)
        s.add(run)
        await s.commit()
        rid = run.id
    await execute_run(
        RunRequest(
            run_id=rid,
            task_id=task_id,
            models=["claude-3-5-haiku-20241022"],
            variant_ids=variant_ids,
            test_case_ids=tc_ids,
            consistency_k=1,
        ),
        db,
    )
    return rid


async def test_ragas_metrics_populated_when_retrieval_context_present(db, stub_ragas):
    task_id, vids, tc_ids = await _seed(db, with_rc=True)
    run_id = await _run_once(db, task_id, vids, tc_ids)

    assert len(stub_ragas.received) == 2
    assert all(c.retrieval_context == ["chunk-a", "chunk-b"] for c in stub_ragas.received)

    async with db() as s:
        sc = (await s.execute(select(Scorecard).where(Scorecard.run_id == run_id))).scalar_one()
        assert sc.ragas_faithfulness == 0.9
        assert sc.ragas_context_precision == 0.7


async def test_ragas_metrics_null_when_no_retrieval_context(db, stub_ragas):
    task_id, vids, tc_ids = await _seed(db, with_rc=False)
    run_id = await _run_once(db, task_id, vids, tc_ids)

    async with db() as s:
        sc = (await s.execute(select(Scorecard).where(Scorecard.run_id == run_id))).scalar_one()
        assert sc.ragas_faithfulness is None
        assert sc.ragas_answer_relevancy is None
        assert sc.accuracy is not None


async def test_ragas_failure_does_not_break_run(db):
    class BoomRunner:
        async def evaluate(self, cases):
            raise RuntimeError("ragas down")

    ragas_runner.set_runner(BoomRunner())
    try:
        task_id, vids, tc_ids = await _seed(db, with_rc=True)
        run_id = await _run_once(db, task_id, vids, tc_ids)
        async with db() as s:
            run = await s.get(Run, run_id)
            assert run.status == RunStatus.COMPLETED
            sc = (await s.execute(select(Scorecard).where(Scorecard.run_id == run_id))).scalar_one()
            assert sc.ragas_faithfulness is None
    finally:
        ragas_runner.set_runner(None)
