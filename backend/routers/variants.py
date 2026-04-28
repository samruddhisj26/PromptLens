from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.database import get_session
from backend.models import PromptVariant, Task
from backend.schemas.prompt_variant import VariantCreate, VariantOut, VariantUpdate
from backend.services import template_engine as te

router = APIRouter(tags=["variants"])


@router.get("/tasks/{task_id}/variants", response_model=list[VariantOut])
async def list_variants(
    task_id: int,
    include_inactive: bool = False,
    session: AsyncSession = Depends(get_session),
):
    stmt = select(PromptVariant).where(PromptVariant.task_id == task_id)
    if not include_inactive:
        stmt = stmt.where(PromptVariant.is_active.is_(True))
    result = await session.execute(stmt.order_by(PromptVariant.name, PromptVariant.version))
    return result.scalars().all()


@router.post(
    "/tasks/{task_id}/variants",
    response_model=VariantOut,
    status_code=status.HTTP_201_CREATED,
)
async def create_variant(
    task_id: int,
    payload: VariantCreate,
    session: AsyncSession = Depends(get_session),
):
    task = await session.get(Task, task_id)
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    try:
        te.validate(payload.template_text)
    except te.TemplateError as e:
        raise HTTPException(status_code=400, detail=str(e))

    variant = PromptVariant(
        task_id=task_id,
        name=payload.name,
        template_text=payload.template_text,
        version=1,
        is_active=True,
    )
    session.add(variant)
    await session.commit()
    await session.refresh(variant)
    return variant


@router.get("/variants/{variant_id}", response_model=VariantOut)
async def get_variant(variant_id: int, session: AsyncSession = Depends(get_session)):
    v = await session.get(PromptVariant, variant_id)
    if v is None:
        raise HTTPException(status_code=404, detail="Variant not found")
    return v


@router.patch("/variants/{variant_id}", response_model=VariantOut)
async def update_variant(
    variant_id: int,
    payload: VariantUpdate,
    session: AsyncSession = Depends(get_session),
):
    """Updating a variant creates a new version row; old row is deactivated."""
    old = await session.get(PromptVariant, variant_id)
    if old is None:
        raise HTTPException(status_code=404, detail="Variant not found")

    new_template = payload.template_text or old.template_text
    new_name = payload.name or old.name
    try:
        te.validate(new_template)
    except te.TemplateError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Find max version for this (task, name)
    result = await session.execute(
        select(PromptVariant.version)
        .where(PromptVariant.task_id == old.task_id, PromptVariant.name == new_name)
        .order_by(PromptVariant.version.desc())
    )
    max_v = result.scalar()
    new_version = (max_v or 0) + 1

    old.is_active = False
    new_variant = PromptVariant(
        task_id=old.task_id,
        name=new_name,
        template_text=new_template,
        version=new_version,
        is_active=True,
    )
    session.add(new_variant)
    await session.commit()
    await session.refresh(new_variant)
    return new_variant


@router.delete("/variants/{variant_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_variant(variant_id: int, session: AsyncSession = Depends(get_session)):
    v = await session.get(PromptVariant, variant_id)
    if v is None:
        raise HTTPException(status_code=404, detail="Variant not found")
    v.is_active = False
    await session.commit()
