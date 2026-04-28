from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from backend.models.run import RunStatus


class RunConfig(BaseModel):
    models: list[str] | None = None
    variant_ids: list[int] | Literal["all"] = "all"
    consistency_k: int = Field(default=3, ge=1, le=10)
    test_case_ids: list[int] | Literal["all"] = "all"


class RunCreated(BaseModel):
    run_id: int
    status: RunStatus


class ScorecardOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    run_id: int
    variant_id: int
    model: str
    accuracy: float | None
    brier_score: float | None
    token_cost_usd: float | None
    semantic_consistency: float | None
    avg_latency_ms: float | None
    deepeval_answer_relevancy: float | None
    deepeval_faithfulness: float | None
    deepeval_hallucination: float | None
    deepeval_g_eval: dict | None
    ragas_faithfulness: float | None
    ragas_answer_relevancy: float | None
    ragas_context_precision: float | None
    ragas_context_recall: float | None
    sample_count: int
    computed_at: datetime


class RunResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    run_id: int
    variant_id: int
    test_case_id: int
    model: str
    raw_output: str | None
    input_tokens: int
    output_tokens: int
    latency_ms: int
    scores: dict
    error: str | None


class RegressionAffected(BaseModel):
    variant_id: int
    model: str
    current: float
    previous: float
    delta: float


class RunDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    status: RunStatus
    triggered_at: datetime
    completed_at: datetime | None
    config_snapshot: dict
    error_message: str | None
    scorecards: list[ScorecardOut]
    results: list[RunResultOut]
    regression_detected: bool = False
    previous_run_id: int | None = None
    regression_affected: list[RegressionAffected] = Field(default_factory=list)


class RunSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    task_id: int
    status: RunStatus
    triggered_at: datetime
    completed_at: datetime | None
    scorecards: list[ScorecardOut]
