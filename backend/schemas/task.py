from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class GEvalCriterion(BaseModel):
    name: str
    criteria: str
    weight: float = 1.0


class TaskCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    description: str | None = None
    model_list: list[str] = Field(default_factory=list)
    eval_criteria: list[GEvalCriterion] = Field(default_factory=list)
    radar_axes: list[str] = Field(default_factory=list)


class TaskUpdate(BaseModel):
    description: str | None = None
    model_list: list[str] | None = None
    eval_criteria: list[GEvalCriterion] | None = None
    radar_axes: list[str] | None = None


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    model_list: list[str]
    eval_criteria: list[dict]
    radar_axes: list[str]
    created_at: datetime
    updated_at: datetime
