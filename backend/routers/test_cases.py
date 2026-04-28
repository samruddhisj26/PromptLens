from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.models import Task
from backend.models import TestCase as TestCaseModel
from backend.schemas.test_case import TestCaseCreate, TestCaseOut, TestCaseUpdate

router = APIRouter(tags=["test_cases"])


@router.get("/tasks/{task_id}/test-cases", response_model=list[TestCaseOut])
async def list_test_cases(
    task_id: int,
    skip: int = 0,
    limit: int = 100,
    session: AsyncSession = Depends(get_session),
):
    stmt = (
        select(TestCaseModel)
        .where(TestCaseModel.task_id == task_id)
        .order_by(TestCaseModel.id)
        .offset(skip)
        .limit(limit)
    )
    result = await session.execute(stmt)
    return result.scalars().all()


@router.get("/tasks/{task_id}/test-cases/count")
async def count_test_cases(task_id: int, session: AsyncSession = Depends(get_session)):
    result = await session.execute(
        select(func.count(TestCaseModel.id)).where(TestCaseModel.task_id == task_id)
    )
    return {"count": result.scalar() or 0}


@router.post(
    "/tasks/{task_id}/test-cases",
    response_model=TestCaseOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_test_case(
    task_id: int,
    payload: TestCaseCreate,
    session: AsyncSession = Depends(get_session),
):
    task = await session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    tc = TestCaseModel(
        task_id=task_id,
        input=payload.input,
        expected_output=payload.expected_output,
        context=payload.context,
        retrieval_context=payload.retrieval_context,
        extra_metadata=payload.extra_metadata,
    )
    session.add(tc)
    await session.commit()
    await session.refresh(tc)
    return tc


@router.patch("/test-cases/{test_case_id}", response_model=TestCaseOut)
async def update_test_case(
    test_case_id: int,
    payload: TestCaseUpdate,
    session: AsyncSession = Depends(get_session),
):
    tc = await session.get(TestCaseModel, test_case_id)
    if tc is None:
        raise HTTPException(status_code=404, detail="Test case not found")
    for k, v in payload.model_dump(exclude_unset=True).items():
        setattr(tc, k, v)
    await session.commit()
    await session.refresh(tc)
    return tc


@router.delete("/test-cases/{test_case_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_test_case(
    test_case_id: int, session: AsyncSession = Depends(get_session)
):
    tc = await session.get(TestCaseModel, test_case_id)
    if tc is None:
        raise HTTPException(status_code=404, detail="Test case not found")
    await session.delete(tc)
    await session.commit()
