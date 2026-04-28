from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    JSON,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base

if TYPE_CHECKING:
    from backend.models.prompt_variant import PromptVariant
    from backend.models.run import Run


class Scorecard(Base):
    __tablename__ = "scorecards"
    __table_args__ = (UniqueConstraint("run_id", "variant_id", "model"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(
        ForeignKey("runs.id", ondelete="CASCADE"), nullable=False
    )
    variant_id: Mapped[int] = mapped_column(
        ForeignKey("prompt_variants.id"), nullable=False
    )
    model: Mapped[str] = mapped_column(String(100), nullable=False)

    # Core
    accuracy: Mapped[float | None] = mapped_column(Float)
    brier_score: Mapped[float | None] = mapped_column(Float)
    token_cost_usd: Mapped[float | None] = mapped_column(Float)
    semantic_consistency: Mapped[float | None] = mapped_column(Float)
    avg_latency_ms: Mapped[float | None] = mapped_column(Float)

    # deepeval
    deepeval_answer_relevancy: Mapped[float | None] = mapped_column(Float)
    deepeval_faithfulness: Mapped[float | None] = mapped_column(Float)
    deepeval_hallucination: Mapped[float | None] = mapped_column(Float)
    deepeval_g_eval: Mapped[dict | None] = mapped_column(JSON)

    # RAGAs
    ragas_faithfulness: Mapped[float | None] = mapped_column(Float)
    ragas_answer_relevancy: Mapped[float | None] = mapped_column(Float)
    ragas_context_precision: Mapped[float | None] = mapped_column(Float)
    ragas_context_recall: Mapped[float | None] = mapped_column(Float)

    sample_count: Mapped[int] = mapped_column(Integer, default=0)
    computed_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    run: Mapped["Run"] = relationship(back_populates="scorecards")
    variant: Mapped["PromptVariant"] = relationship(back_populates="scorecards")
