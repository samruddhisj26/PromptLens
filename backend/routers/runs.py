import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from sse_starlette.sse import EventSourceResponse

from backend.database import SessionLocal, get_session
from backend.models import (
    PromptVariant,
    Run,
    RunResult,
    RunStatus,
    Scorecard,
    Task,
)
from backend.models import TestCase as TestCaseModel
from backend.schemas.run import RunConfig, RunCreated, RunDetail, RunSummary
from backend.services.evaluation import RunRequest, detect_regression, execute_run
from backend.services.suggest_service import suggest_for_variants
from backend.tasks import event_bus
from pydantic import BaseModel

router = APIRouter(tags=["runs"])


@router.post(
    "/tasks/{task_id}/run",
    response_model=RunCreated,
    status_code=status.HTTP_202_ACCEPTED,
)
async def trigger_run(
    task_id: int,
    cfg: RunConfig,
    background: BackgroundTasks,
    session: AsyncSession = Depends(get_session),
):
    task = await session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")

    models = cfg.models or task.model_list
    if not models:
        raise HTTPException(status_code=400, detail="No models configured for this run")

    if cfg.variant_ids == "all":
        v_q = await session.execute(
            select(PromptVariant.id).where(
                PromptVariant.task_id == task_id, PromptVariant.is_active.is_(True)
            )
        )
        variant_ids = [row[0] for row in v_q.all()]
    else:
        variant_ids = cfg.variant_ids
    if not variant_ids:
        raise HTTPException(status_code=400, detail="No variants found for this task")

    if cfg.test_case_ids == "all":
        tc_q = await session.execute(
            select(TestCaseModel.id).where(TestCaseModel.task_id == task_id)
        )
        test_case_ids = [row[0] for row in tc_q.all()]
    else:
        test_case_ids = cfg.test_case_ids
    if not test_case_ids:
        raise HTTPException(status_code=400, detail="No test cases for this task")

    run = Run(
        task_id=task_id,
        status=RunStatus.PENDING,
        config_snapshot={
            "models": models,
            "variant_ids": variant_ids,
            "test_case_ids": test_case_ids,
            "consistency_k": cfg.consistency_k,
        },
    )
    session.add(run)
    await session.commit()
    await session.refresh(run)

    request = RunRequest(
        run_id=run.id,
        task_id=task_id,
        models=models,
        variant_ids=variant_ids,
        test_case_ids=test_case_ids,
        consistency_k=cfg.consistency_k,
    )
    background.add_task(execute_run, request, SessionLocal)
    return RunCreated(run_id=run.id, status=run.status)


@router.get("/runs/{run_id}", response_model=RunDetail)
async def get_run(run_id: int, session: AsyncSession = Depends(get_session)):
    stmt = (
        select(Run)
        .where(Run.id == run_id)
        .options(selectinload(Run.scorecards), selectinload(Run.results))
    )
    run = (await session.execute(stmt)).scalar_one_or_none()
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")

    info = await detect_regression(session, run_id)
    detail = RunDetail.model_validate(run)
    detail.regression_detected = info.detected
    detail.previous_run_id = info.previous_run_id
    detail.regression_affected = [
        {
            "variant_id": a["variant_id"],
            "model": a["model"],
            "current": a["current"],
            "previous": a["previous"],
            "delta": a["delta"],
        }
        for a in info.affected
    ]  # type: ignore[assignment]
    return detail


@router.get("/runs/{run_id}/status")
async def stream_run_status(run_id: int):
    queue = event_bus.subscribe(run_id)

    async def event_stream() -> AsyncIterator[dict]:
        try:
            while True:
                try:
                    evt = await asyncio.wait_for(queue.get(), timeout=30.0)
                except asyncio.TimeoutError:
                    yield {"event": "ping", "data": "{}"}
                    continue
                yield {"event": evt.get("event", "message"), "data": json.dumps(evt)}
                if evt.get("event") in ("completed", "error", "cancelled"):
                    break
        finally:
            event_bus.unsubscribe(run_id, queue)

    return EventSourceResponse(event_stream())


@router.delete("/runs/{run_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_run(run_id: int, session: AsyncSession = Depends(get_session)):
    run = await session.get(Run, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    if run.status not in (RunStatus.PENDING, RunStatus.RUNNING):
        raise HTTPException(
            status_code=409,
            detail=f"Cannot cancel run in status '{run.status.value}'",
        )
    event_bus.request_cancellation(run_id)


class SuggestRequest(BaseModel):
    variant_ids: list[int]
    judge_model: str = "claude-3-5-sonnet-20241022"


class SuggestionOut(BaseModel):
    variant_id: int
    variant_name: str
    suggested_rewrite: str
    rationale: str


@router.post("/runs/{run_id}/suggest", response_model=list[SuggestionOut])
async def suggest_rewrites(
    run_id: int,
    req: SuggestRequest,
    session: AsyncSession = Depends(get_session),
):
    run = await session.get(Run, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    suggestions = await suggest_for_variants(
        session, run_id, req.variant_ids, judge_model=req.judge_model
    )
    return [SuggestionOut(**s.__dict__) for s in suggestions]


@router.get("/tasks/{task_id}/history", response_model=list[RunSummary])
async def task_history(task_id: int, session: AsyncSession = Depends(get_session)):
    stmt = (
        select(Run)
        .where(Run.task_id == task_id)
        .options(selectinload(Run.scorecards))
        .order_by(Run.triggered_at.desc())
    )
    runs = (await session.execute(stmt)).scalars().all()
    return runs
