import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from backend.models import (
    PromptVariant,
    Run,
    RunResult,
    RunStatus,
    Scorecard,
    Task,
    TestCase,
)


async def test_create_task(db_session):
    task = Task(
        name="summarize",
        description="Summarize a doc",
        model_list=["claude-3-5-sonnet-20241022"],
        eval_criteria=[{"name": "Conciseness", "criteria": "Is it concise?"}],
    )
    db_session.add(task)
    await db_session.commit()

    result = await db_session.execute(select(Task).where(Task.name == "summarize"))
    fetched = result.scalar_one()
    assert fetched.id is not None
    assert fetched.model_list == ["claude-3-5-sonnet-20241022"]
    assert fetched.eval_criteria[0]["name"] == "Conciseness"
    assert fetched.created_at is not None


async def test_task_name_unique(db_session):
    db_session.add(Task(name="dup"))
    await db_session.commit()
    db_session.add(Task(name="dup"))
    with pytest.raises(IntegrityError):
        await db_session.commit()


async def test_variant_with_versioning(db_session):
    task = Task(name="t1")
    db_session.add(task)
    await db_session.flush()

    v1 = PromptVariant(
        task_id=task.id, name="default", template_text="Q: {{input}}", version=1
    )
    v2 = PromptVariant(
        task_id=task.id, name="default", template_text="Q: {{input}}!", version=2
    )
    db_session.add_all([v1, v2])
    await db_session.commit()

    # same (task, name, version=1) should fail
    db_session.add(
        PromptVariant(
            task_id=task.id, name="default", template_text="x {{input}}", version=1
        )
    )
    with pytest.raises(IntegrityError):
        await db_session.commit()


async def test_test_case_with_rag_fields(db_session):
    task = Task(name="rag-task")
    db_session.add(task)
    await db_session.flush()

    tc = TestCase(
        task_id=task.id,
        input="What is X?",
        expected_output="X is Y",
        context="X is defined as Y in the source.",
        retrieval_context=["chunk-a", "chunk-b"],
        extra_metadata={"tag": "edge-case"},
    )
    db_session.add(tc)
    await db_session.commit()

    fetched = (await db_session.execute(select(TestCase))).scalar_one()
    assert fetched.retrieval_context == ["chunk-a", "chunk-b"]
    assert fetched.extra_metadata == {"tag": "edge-case"}


async def test_run_lifecycle(db_session):
    task = Task(name="t-run")
    db_session.add(task)
    await db_session.flush()

    run = Run(task_id=task.id, status=RunStatus.PENDING, config_snapshot={"k": 3})
    db_session.add(run)
    await db_session.commit()

    fetched = (await db_session.execute(select(Run))).scalar_one()
    assert fetched.status == RunStatus.PENDING
    assert fetched.config_snapshot == {"k": 3}


async def test_full_relationship_chain(db_session):
    task = Task(name="full")
    db_session.add(task)
    await db_session.flush()

    variant = PromptVariant(task_id=task.id, name="v1", template_text="{{input}}")
    tc = TestCase(task_id=task.id, input="hi", expected_output="hello")
    run = Run(task_id=task.id, status=RunStatus.RUNNING)
    db_session.add_all([variant, tc, run])
    await db_session.flush()

    rr = RunResult(
        run_id=run.id,
        variant_id=variant.id,
        test_case_id=tc.id,
        model="claude-3-5-sonnet-20241022",
        raw_output="hello",
        input_tokens=10,
        output_tokens=5,
        latency_ms=120,
        scores={"accuracy": 0.95},
    )
    sc = Scorecard(
        run_id=run.id,
        variant_id=variant.id,
        model="claude-3-5-sonnet-20241022",
        accuracy=0.95,
        token_cost_usd=0.0001,
        sample_count=1,
    )
    db_session.add_all([rr, sc])
    await db_session.commit()

    fetched_run = (await db_session.execute(select(Run))).scalar_one()
    await db_session.refresh(fetched_run, ["results", "scorecards"])
    assert len(fetched_run.results) == 1
    assert len(fetched_run.scorecards) == 1
    assert fetched_run.results[0].scores["accuracy"] == 0.95


async def test_scorecard_unique_per_run_variant_model(db_session):
    task = Task(name="scu")
    db_session.add(task)
    await db_session.flush()
    variant = PromptVariant(task_id=task.id, name="v", template_text="{{input}}")
    run = Run(task_id=task.id)
    db_session.add_all([variant, run])
    await db_session.flush()

    db_session.add(Scorecard(run_id=run.id, variant_id=variant.id, model="m1"))
    await db_session.commit()
    db_session.add(Scorecard(run_id=run.id, variant_id=variant.id, model="m1"))
    with pytest.raises(IntegrityError):
        await db_session.commit()
