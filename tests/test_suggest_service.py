"""Tests for suggest_service: parsing + end-to-end with stubbed LLM."""
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from backend.models import Base, PromptVariant, Run, RunResult, RunStatus, Task
from backend.services import anthropic_client
from backend.services.anthropic_client import LLMResponse
from backend.services.suggest_service import _parse_response, suggest_for_variants


def test_parse_response_plain_json():
    rewrite, rationale = _parse_response('{"suggested_rewrite": "X", "rationale": "Y"}')
    assert rewrite == "X" and rationale == "Y"


def test_parse_response_markdown_fenced():
    rewrite, rationale = _parse_response(
        '```json\n{"suggested_rewrite": "A", "rationale": "B"}\n```'
    )
    assert rewrite == "A" and rationale == "B"


def test_parse_response_invalid_returns_raw():
    rewrite, rationale = _parse_response("not json")
    assert rewrite == "not json"
    assert "did not return valid JSON" in rationale


class FakeLLM:
    def __init__(self, text):
        self.text = text
        self.calls = 0

    async def complete(self, **kwargs):
        self.calls += 1
        return LLMResponse(text=self.text, input_tokens=10, output_tokens=10, latency_ms=5)


@pytest_asyncio.fixture
async def db():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    yield SessionLocal
    await engine.dispose()


async def test_suggest_for_variants_returns_suggestion(db):
    fake = FakeLLM(
        '{"suggested_rewrite": "Better: {{input}}", "rationale": "More directive."}'
    )
    anthropic_client.set_client(fake)
    try:
        async with db() as s:
            t = Task(name="t", model_list=["claude-3-5-haiku-20241022"])
            s.add(t)
            await s.flush()
            v = PromptVariant(task_id=t.id, name="v0", template_text="Q: {{input}}")
            s.add(v)
            await s.flush()
            run = Run(task_id=t.id, status=RunStatus.COMPLETED)
            s.add(run)
            await s.flush()
            s.add(
                RunResult(
                    run_id=run.id,
                    variant_id=v.id,
                    test_case_id=1,
                    model="claude-3-5-haiku-20241022",
                    raw_output="bad",
                    input_tokens=1,
                    output_tokens=1,
                    latency_ms=1,
                    scores={"accuracy": 0.2},
                )
            )
            await s.commit()
            run_id, variant_id = run.id, v.id

        async with db() as s:
            out = await suggest_for_variants(s, run_id, [variant_id])

        assert len(out) == 1
        assert out[0].suggested_rewrite == "Better: {{input}}"
        assert out[0].variant_id == variant_id
        assert fake.calls == 1
    finally:
        anthropic_client.set_client(None)


async def test_suggest_skips_variant_with_no_results(db):
    anthropic_client.set_client(FakeLLM('{"suggested_rewrite": "x", "rationale": "y"}'))
    try:
        async with db() as s:
            t = Task(name="t", model_list=[])
            s.add(t)
            await s.flush()
            v = PromptVariant(task_id=t.id, name="v0", template_text="{{input}}")
            s.add(v)
            run = Run(task_id=t.id, status=RunStatus.COMPLETED)
            s.add(run)
            await s.commit()
            rid, vid = run.id, v.id
        async with db() as s:
            out = await suggest_for_variants(s, rid, [vid])
        assert out == []
    finally:
        anthropic_client.set_client(None)
