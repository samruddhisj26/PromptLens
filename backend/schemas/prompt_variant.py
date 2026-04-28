from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class VariantCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    template_text: str = Field(..., min_length=1)


class VariantUpdate(BaseModel):
    template_text: str | None = None
    name: str | None = None


class VariantOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    name: str
    template_text: str
    version: int
    is_active: bool
    created_at: datetime
