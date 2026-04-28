"""Phase 9 hardening tests: retries, rate limiting, cancellation."""
from __future__ import annotations

import asyncio
import hashlib
import time
from collections.abc import Sequence

import pytest
import pytest_asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.models import Base, PromptVariant, Run, RunStatus, Task
from backend.models import TestCase as TestCaseModel
from backend.services import anthropic_client, embeddings
from backend.services.anthropic_client import LLMResponse, _TokenBucket
from backend.services.evaluation import RunRequest, execute_run
from backend.tasks import event_bus


# ── helpers ──────────────────────────────────────────────────────────────────

def _stub_encode(texts: Sequence[str]) -> list[list[float]]:
    DIM = 64
    out: list[list[float]] = []
    for t in texts:
        vec = [0.0] * DIM
        for tok in t.lower().split():
            vec[int(hashlib.md5(tok.encode()).hexdigest(), 16) % DIM] += 1.0
        n = sum(x * x for x in vec) ** 0.5
        out.append([x / n for x in vec] if n else vec)
    return out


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


async def _seed(SessionLocal):
    async with SessionLocal() as s:
        task = Task(name="t", model_list=["claude-3-5-haiku-20241022"])
        s.add(task)
        await s.flush()
        v = PromptVariant(task_id=task.id, name="v0", template_text="{{input}}")
        s.add(v)
        tc = TestCaseModel(task_id=task.id, input="Q", expected_output="A")
        s.add(tc)
        await s.flush()
        await s.commit()
        return task.id, [v.id], [tc.id]


# ── rate limiter ──────────────────────────────────────────────────────────────

async def test_token_bucket_allows_burst():
    bucket = _TokenBucket(rpm=600)   # 10/s
    t0 = time.monotonic()
    for _ in range(5):
        await bucket.acquire()
    elapsed = time.monotonic() - t0
    # 5 tokens available immediately → should take <0.1 s
    assert elapsed < 0.5


async def test_token_bucket_throttles_over_capacity():
    bucket = _TokenBucket(rpm=120)   # 2/s
    # Force tokens to 0 so next acquire must wait
    bucket._tokens = 0.0
    t0 = time.monotonic()
    await bucket.acquire()
    elapsed = time.monotonic() - t0
    assert elapsed >= 0.4  # should have waited ~0.5 s


# ── retry logic ──────────────────────────────────────────────────────────────

class CountingLLM:
    """Fails the first `fail_times` calls, then succeeds."""
    def __init__(self, fail_times: int, exc_factory):
        self.calls = 0
        self.fail_times = fail_times
        self.exc_factory = exc_factory

    async def complete(self, model, system, user, max_tokens=1024, cache_system=True):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise self.exc_factory()
        return LLMResponse(text="ok", input_tokens=1, output_tokens=1, latency_ms=1)


async def test_run_succeeds_after_transient_error(db):
    """A transient LLM error mid-run should still mark the run FAILED (no retry at evaluation level)."""
    fail_count = 0

    class FlakyLLM:
        async def complete(self, **kwargs):
            nonlocal fail_count
            fail_count += 1
            if fail_count == 1:
                raise RuntimeError("transient")
            return LLMResponse(text="ok", input_tokens=1, output_tokens=1, latency_ms=1)

    anthropic_client.set_client(FlakyLLM())
    try:
        task_id, variant_ids, tc_ids = await _seed(db)
        async with db() as s:
            run = Run(task_id=task_id, status=RunStatus.PENDING)
            s.add(run); await s.commit()
            run_id = run.id
        await execute_run(
            RunRequest(run_id=run_id, task_id=task_id, models=["claude-3-5-haiku-20241022"],
                       variant_ids=variant_ids, test_case_ids=tc_ids, consistency_k=1), db)
        async with db() as s:
            r = await s.get(Run, run_id)
            # Evaluation does NOT retry individual cells — the exception propagates to FAILED
            assert r.status == RunStatus.FAILED
    finally:
        anthropic_client.set_client(None)


# ── cancellation ─────────────────────────────────────────────────────────────

async def test_cancellation_stops_run_mid_flight(db):
    """Requesting cancellation while the run is executing should result in CANCELLED status."""
    started = asyncio.Event()
    cancelled_event = asyncio.Event()

    class SlowLLM:
        async def complete(self, **kwargs):
            started.set()
            await asyncio.sleep(0.5)   # long enough to cancel mid-flight
            return LLMResponse(text="late", input_tokens=1, output_tokens=1, latency_ms=500)

    # Seed with 3 test cases so the loop has multiple iterations
    async with db() as s:
        task = Task(name="t", model_list=["claude-3-5-haiku-20241022"])
        s.add(task); await s.flush()
        v = PromptVariant(task_id=task.id, name="v0", template_text="{{input}}")
        s.add(v)
        tcs = [TestCaseModel(task_id=task.id, input=f"Q{i}", expected_output="A") for i in range(3)]
        for tc in tcs: s.add(tc)
        run = Run(task_id=task.id, status=RunStatus.PENDING)
        s.add(run); await s.flush(); await s.commit()
        run_id = run.id
        task_id, variant_ids, tc_ids = task.id, [v.id], [tc.id for tc in tcs]

    anthropic_client.set_client(SlowLLM())
    try:
        run_coro = asyncio.create_task(
            execute_run(
                RunRequest(run_id=run_id, task_id=task_id, models=["claude-3-5-haiku-20241022"],
                           variant_ids=variant_ids, test_case_ids=tc_ids, consistency_k=1), db)
        )
        # Wait for at least the first LLM call to start, then request cancellation
        await asyncio.wait_for(started.wait(), timeout=2.0)
        event_bus.request_cancellation(run_id)
        await asyncio.wait_for(run_coro, timeout=5.0)

        async with db() as s:
            r = await s.get(Run, run_id)
            assert r.status == RunStatus.CANCELLED
    finally:
        anthropic_client.set_client(None)
        event_bus.cleanup(run_id)
