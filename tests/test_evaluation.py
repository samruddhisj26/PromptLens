"""End-to-end tests for the evaluation engine using mocked LLM + stub embeddings."""
import hashlib
from collections.abc import Sequence

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.models import (
    Base,
    PromptVariant,
    Run,
    RunResult,
    RunStatus,
    Scorecard,
    Task,
)
from backend.models import TestCase as TestCaseModel
from backend.services import anthropic_client, embeddings
from backend.services.anthropic_client import LLMResponse
from backend.services.evaluation import RunRequest, detect_regression, execute_run


# --- stubs ---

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
    def __init__(self, responses: dict[str, str] | None = None):
        # Maps user prompt → fixed response. Otherwise echoes the prompt.
        self.responses = responses or {}
        self.call_count = 0

    async def complete(
        self,
        model: str,
        system: str | None,
        user: str,
        max_tokens: int = 1024,
        cache_system: bool = True,
    ) -> LLMResponse:
        self.call_count += 1
        text = self.responses.get(user, f"echo: {user}")
        return LLMResponse(
            text=text,
            input_tokens=len(user.split()),
            output_tokens=len(text.split()),
            latency_ms=10,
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
    llm = StubLLM()
    anthropic_client.set_client(llm)
    yield llm
    anthropic_client.set_client(None)


async def _seed_task(SessionLocal, n_variants=1, n_test_cases=2):
    async with SessionLocal() as s:
        task = Task(name="t", model_list=["claude-3-5-haiku-20241022"])
        s.add(task)
        await s.flush()
        variants = []
        for i in range(n_variants):
            v = PromptVariant(
                task_id=task.id,
                name=f"v{i}",
                template_text="Question: {{input}}\nAnswer:",
            )
            s.add(v)
            variants.append(v)
        test_cases = []
        for i in range(n_test_cases):
            tc = TestCaseModel(
                task_id=task.id,
                input=f"Q{i}",
                expected_output=f"echo: Question: Q{i}\nAnswer:",
            )
            s.add(tc)
            test_cases.append(tc)
        await s.flush()
        await s.commit()
        return task.id, [v.id for v in variants], [tc.id for tc in test_cases]


async def test_executes_full_run(db, stub_llm):
    task_id, variant_ids, tc_ids = await _seed_task(db, n_variants=1, n_test_cases=2)

    async with db() as s:
        run = Run(task_id=task_id, status=RunStatus.PENDING)
        s.add(run)
        await s.commit()
        await s.refresh(run)
        run_id = run.id

    request = RunRequest(
        run_id=run_id,
        task_id=task_id,
        models=["claude-3-5-haiku-20241022"],
        variant_ids=variant_ids,
        test_case_ids=tc_ids,
        consistency_k=1,
    )
    await execute_run(request, db)

    async with db() as s:
        run = await s.get(Run, run_id)
        assert run.status == RunStatus.COMPLETED
        assert run.completed_at is not None

        results = (await s.execute(select(RunResult).where(RunResult.run_id == run_id))).scalars().all()
        assert len(results) == 2  # 1 variant × 1 model × 2 test cases

        scs = (await s.execute(select(Scorecard).where(Scorecard.run_id == run_id))).scalars().all()
        assert len(scs) == 1  # 1 variant × 1 model
        sc = scs[0]
        assert sc.sample_count == 2
        assert sc.accuracy == pytest.approx(1.0)  # echo matches exactly
        assert sc.token_cost_usd > 0
        assert sc.avg_latency_ms == 10


async def test_consistency_runs_k_extras(db, stub_llm):
    task_id, variant_ids, tc_ids = await _seed_task(db, n_variants=1, n_test_cases=1)

    async with db() as s:
        run = Run(task_id=task_id, status=RunStatus.PENDING)
        s.add(run)
        await s.commit()
        run_id = run.id

    request = RunRequest(
        run_id=run_id,
        task_id=task_id,
        models=["claude-3-5-haiku-20241022"],
        variant_ids=variant_ids,
        test_case_ids=tc_ids,
        consistency_k=3,
    )
    await execute_run(request, db)

    # 1 variant × 1 model × 1 test_case × consistency_k=3 → 3 LLM calls
    assert stub_llm.call_count == 3

    async with db() as s:
        rr = (await s.execute(select(RunResult).where(RunResult.run_id == run_id))).scalar_one()
        assert rr.consistency_outputs is not None
        assert len(rr.consistency_outputs) == 2  # k-1 extras
        sc = (await s.execute(select(Scorecard).where(Scorecard.run_id == run_id))).scalar_one()
        assert sc.semantic_consistency == pytest.approx(1.0)  # all outputs identical


async def test_runs_multiple_variants_and_models(db, stub_llm):
    task_id, variant_ids, tc_ids = await _seed_task(db, n_variants=2, n_test_cases=2)

    async with db() as s:
        run = Run(task_id=task_id, status=RunStatus.PENDING)
        s.add(run)
        await s.commit()
        run_id = run.id

    request = RunRequest(
        run_id=run_id,
        task_id=task_id,
        models=["claude-3-5-haiku-20241022", "claude-3-5-sonnet-20241022"],
        variant_ids=variant_ids,
        test_case_ids=tc_ids,
        consistency_k=1,
    )
    await execute_run(request, db)

    async with db() as s:
        results = (await s.execute(select(RunResult).where(RunResult.run_id == run_id))).scalars().all()
        # 2 variants × 2 models × 2 test cases = 8
        assert len(results) == 8
        scs = (await s.execute(select(Scorecard).where(Scorecard.run_id == run_id))).scalars().all()
        # 2 variants × 2 models = 4
        assert len(scs) == 4


async def test_failed_run_marks_status(db, stub_llm):
    """If LLM raises, the run is marked FAILED with error_message."""
    class BoomLLM:
        async def complete(self, **kwargs):
            raise RuntimeError("API down")

    anthropic_client.set_client(BoomLLM())

    task_id, variant_ids, tc_ids = await _seed_task(db, n_variants=1, n_test_cases=1)
    async with db() as s:
        run = Run(task_id=task_id, status=RunStatus.PENDING)
        s.add(run)
        await s.commit()
        run_id = run.id

    request = RunRequest(
        run_id=run_id,
        task_id=task_id,
        models=["claude-3-5-haiku-20241022"],
        variant_ids=variant_ids,
        test_case_ids=tc_ids,
        consistency_k=1,
    )
    await execute_run(request, db)

    async with db() as s:
        run = await s.get(Run, run_id)
        assert run.status == RunStatus.FAILED
        assert "API down" in (run.error_message or "")


async def test_regression_detected_when_accuracy_drops(db, stub_llm):
    """First run gets perfect accuracy; second run with broken LLM → regression."""
    task_id, variant_ids, tc_ids = await _seed_task(db, n_variants=1, n_test_cases=2)

    # Run 1 — passes perfectly
    async with db() as s:
        run1 = Run(task_id=task_id, status=RunStatus.PENDING)
        s.add(run1)
        await s.commit()
        run1_id = run1.id
    req = RunRequest(
        run_id=run1_id,
        task_id=task_id,
        models=["claude-3-5-haiku-20241022"],
        variant_ids=variant_ids,
        test_case_ids=tc_ids,
        consistency_k=1,
    )
    await execute_run(req, db)

    # Run 2 — LLM returns a fixed wrong answer
    class WrongLLM(StubLLM):
        async def complete(self, **kwargs):
            self.call_count += 1
            return LLMResponse(
                text="totally unrelated garbage tokens",
                input_tokens=5,
                output_tokens=4,
                latency_ms=10,
            )

    anthropic_client.set_client(WrongLLM())
    async with db() as s:
        run2 = Run(task_id=task_id, status=RunStatus.PENDING)
        s.add(run2)
        await s.commit()
        run2_id = run2.id
    req2 = RunRequest(
        run_id=run2_id,
        task_id=task_id,
        models=["claude-3-5-haiku-20241022"],
        variant_ids=variant_ids,
        test_case_ids=tc_ids,
        consistency_k=1,
    )
    await execute_run(req2, db)

    async with db() as s:
        info = await detect_regression(s, run2_id)
        assert info.detected is True
        assert info.previous_run_id == run1_id
        assert len(info.affected) == 1
        assert info.affected[0]["delta"] < -0.05


async def test_no_regression_on_first_run(db, stub_llm):
    task_id, variant_ids, tc_ids = await _seed_task(db, n_variants=1, n_test_cases=1)
    async with db() as s:
        run = Run(task_id=task_id, status=RunStatus.PENDING)
        s.add(run)
        await s.commit()
        run_id = run.id
    req = RunRequest(
        run_id=run_id,
        task_id=task_id,
        models=["claude-3-5-haiku-20241022"],
        variant_ids=variant_ids,
        test_case_ids=tc_ids,
        consistency_k=1,
    )
    await execute_run(req, db)

    async with db() as s:
        info = await detect_regression(s, run_id)
        assert info.detected is False
        assert info.previous_run_id is None
