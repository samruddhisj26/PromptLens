from typing import TYPE_CHECKING

from sqlalchemy import JSON, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.models.base import Base

if TYPE_CHECKING:
    from backend.models.prompt_variant import PromptVariant
    from backend.models.run import Run
    from backend.models.test_case import TestCase


class RunResult(Base):
    __tablename__ = "run_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[int] = mapped_column(
        ForeignKey("runs.id", ondelete="CASCADE"), nullable=False
    )
    variant_id: Mapped[int] = mapped_column(
        ForeignKey("prompt_variants.id"), nullable=False
    )
    test_case_id: Mapped[int] = mapped_column(
        ForeignKey("test_cases.id"), nullable=False
    )
    model: Mapped[str] = mapped_column(String(100), nullable=False)
    raw_output: Mapped[str | None] = mapped_column(Text)
    consistency_outputs: Mapped[list[str] | None] = mapped_column(JSON)
    input_tokens: Mapped[int] = mapped_column(Integer, default=0)
    output_tokens: Mapped[int] = mapped_column(Integer, default=0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    scores: Mapped[dict] = mapped_column(JSON, default=dict)
    attempt_index: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text)

    run: Mapped["Run"] = relationship(back_populates="results")
    variant: Mapped["PromptVariant"] = relationship(back_populates="results")
    test_case: Mapped["TestCase"] = relationship(back_populates="results")
