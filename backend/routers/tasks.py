from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.models import Task, TestCase
from backend.schemas.task import TaskCreate, TaskOut, TaskUpdate
from backend.schemas.test_case import ImportResult
from backend.services.csv_import import CSVImportError, parse_csv

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskOut])
async def list_tasks(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Task).order_by(Task.created_at.desc()))
    return result.scalars().all()


@router.post("", response_model=TaskOut, status_code=status.HTTP_201_CREATED)
async def create_task(payload: TaskCreate, session: AsyncSession = Depends(get_session)):
    task = Task(
        name=payload.name,
        description=payload.description,
        model_list=payload.model_list,
        eval_criteria=[c.model_dump() for c in payload.eval_criteria],
        radar_axes=payload.radar_axes,
    )
    session.add(task)
    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(status_code=409, detail=f"Task '{payload.name}' already exists")
    await session.refresh(task)
    return task


@router.get("/{task_id}", response_model=TaskOut)
async def get_task(task_id: int, session: AsyncSession = Depends(get_session)):
    task = await session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    return task


@router.patch("/{task_id}", response_model=TaskOut)
async def update_task(
    task_id: int, payload: TaskUpdate, session: AsyncSession = Depends(get_session)
):
    task = await session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    data = payload.model_dump(exclude_unset=True)
    if "eval_criteria" in data and data["eval_criteria"] is not None:
        data["eval_criteria"] = [
            c.model_dump() if hasattr(c, "model_dump") else c for c in data["eval_criteria"]
        ]
    for k, v in data.items():
        setattr(task, k, v)
    await session.commit()
    await session.refresh(task)
    return task


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_task(task_id: int, session: AsyncSession = Depends(get_session)):
    task = await session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    await session.delete(task)
    await session.commit()


@router.post("/{task_id}/import-csv", response_model=ImportResult)
async def import_csv(
    task_id: int,
    file: UploadFile = File(...),
    replace: bool = False,
    session: AsyncSession = Depends(get_session),
):
    task = await session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    raw = await file.read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="CSV must be UTF-8")
    try:
        result = parse_csv(text)
    except CSVImportError as e:
        raise HTTPException(status_code=400, detail=str(e))

    if replace:
        existing = await session.execute(
            select(TestCase).where(TestCase.task_id == task_id)
        )
        for tc in existing.scalars().all():
            await session.delete(tc)

    for row in result.rows:
        session.add(
            TestCase(
                task_id=task_id,
                input=row.input,
                expected_output=row.expected_output,
                context=row.context,
                retrieval_context=row.retrieval_context,
                extra_metadata=row.extra_metadata,
            )
        )
    await session.commit()

    return ImportResult(
        imported=len(result.rows),
        has_context=result.has_context,
        has_retrieval_context=result.has_retrieval_context,
        extra_columns=result.extra_columns,
    )
