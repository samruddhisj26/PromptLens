from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class TestCaseCreate(BaseModel):
    input: str = Field(..., min_length=1)
    expected_output: str = Field(..., min_length=1)
    context: str | None = None
    retrieval_context: list[str] | None = None
    extra_metadata: dict = Field(default_factory=dict)


class TestCaseUpdate(BaseModel):
    input: str | None = None
    expected_output: str | None = None
    context: str | None = None
    retrieval_context: list[str] | None = None
    extra_metadata: dict | None = None


class TestCaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    input: str
    expected_output: str
    context: str | None
    retrieval_context: list[str] | None
    extra_metadata: dict
    created_at: datetime


class ImportResult(BaseModel):
    imported: int
    has_context: bool
    has_retrieval_context: bool
    extra_columns: list[str]
