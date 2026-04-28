"""Use Claude to suggest rewrites for variants whose accuracy regressed.

For each requested variant: pull a few low-scoring run results (input + actual + expected),
ask Claude for a rewritten prompt template + rationale.
"""
from __future__ import annotations

import json
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models import PromptVariant, RunResult
from backend.services import anthropic_client

SUGGEST_SYSTEM = """You are a prompt engineering expert. Given a prompt template that \
underperforms on a small set of test cases, propose a rewritten template that should improve \
accuracy without removing the {{input}} placeholder. Respond as strict JSON: \
{"suggested_rewrite": "<full template>", "rationale": "<2-3 sentences>"}."""


@dataclass
class Suggestion:
    variant_id: int
    variant_name: str
    suggested_rewrite: str
    rationale: str


def _build_user_prompt(variant: PromptVariant, samples: list[RunResult]) -> str:
    parts = [
        f"Current template:\n```\n{variant.template_text}\n```",
        "Failing or low-accuracy test cases:",
    ]
    for s in samples:
        scores = s.scores or {}
        parts.append(
            f"- Accuracy: {scores.get('accuracy')!r}\n  Output: {s.raw_output!r}"
        )
    parts.append("Return JSON only.")
    return "\n\n".join(parts)


async def suggest_for_variants(
    session: AsyncSession,
    run_id: int,
    variant_ids: list[int],
    judge_model: str = "claude-3-5-sonnet-20241022",
    sample_limit: int = 5,
) -> list[Suggestion]:
    client = anthropic_client.get_client()
    out: list[Suggestion] = []
    for vid in variant_ids:
        variant = await session.get(PromptVariant, vid)
        if variant is None:
            continue
        samples = (
            await session.execute(
                select(RunResult)
                .where(RunResult.run_id == run_id, RunResult.variant_id == vid)
                .limit(sample_limit)
            )
        ).scalars().all()
        if not samples:
            continue
        # Sort lowest-accuracy first
        samples = sorted(
            samples,
            key=lambda r: (r.scores or {}).get("accuracy") or 0.0,
        )[:sample_limit]
        user_prompt = _build_user_prompt(variant, samples)
        resp = await client.complete(
            model=judge_model,
            system=SUGGEST_SYSTEM,
            user=user_prompt,
            max_tokens=1024,
        )
        rewrite, rationale = _parse_response(resp.text)
        out.append(
            Suggestion(
                variant_id=vid,
                variant_name=variant.name,
                suggested_rewrite=rewrite,
                rationale=rationale,
            )
        )
    return out


def _parse_response(text: str) -> tuple[str, str]:
    """Extract JSON from the model's response — tolerate stray markdown fencing."""
    s = text.strip()
    if s.startswith("```"):
        s = s.strip("`")
        if s.startswith("json"):
            s = s[4:].strip()
    try:
        data = json.loads(s)
        return str(data.get("suggested_rewrite", "")), str(data.get("rationale", ""))
    except json.JSONDecodeError:
        return text, "(model did not return valid JSON; raw response above)"
