"""`promptlens compare <run-id-1> <run-id-2>` — show metric deltas between two runs."""
from __future__ import annotations

import asyncio
import csv
import json
import sys
from dataclasses import dataclass

import typer
from rich.console import Console
from rich.table import Table
from sqlalchemy import select

from backend.database import SessionLocal
from backend.models import Scorecard

console = Console()


METRICS = [
    ("accuracy", "Accuracy", True),
    ("brier_score", "Brier", False),
    ("token_cost_usd", "Cost", False),
    ("semantic_consistency", "Consistency", True),
    ("avg_latency_ms", "Latency", False),
    ("deepeval_answer_relevancy", "AnswerRel", True),
    ("deepeval_faithfulness", "Faithfulness", True),
    ("deepeval_hallucination", "Halluc", False),
]


@dataclass
class DeltaRow:
    variant_id: int
    model: str
    metric: str
    a: float | None
    b: float | None
    delta: float | None
    higher_is_better: bool


async def _load(run_id: int) -> dict[tuple[int, str], Scorecard]:
    async with SessionLocal() as s:
        rows = (await s.execute(select(Scorecard).where(Scorecard.run_id == run_id))).scalars().all()
        return {(r.variant_id, r.model): r for r in rows}


def _delta_rows(
    a_map: dict[tuple[int, str], Scorecard],
    b_map: dict[tuple[int, str], Scorecard],
) -> list[DeltaRow]:
    keys = sorted(set(a_map) | set(b_map))
    out: list[DeltaRow] = []
    for k in keys:
        for attr, label, hib in METRICS:
            av = getattr(a_map.get(k), attr, None) if k in a_map else None
            bv = getattr(b_map.get(k), attr, None) if k in b_map else None
            d = (bv - av) if (av is not None and bv is not None) else None
            out.append(DeltaRow(k[0], k[1], label, av, bv, d, hib))
    return out


def _format_value(v: float | None) -> str:
    return "—" if v is None else f"{v:.3f}"


def _format_delta(d: DeltaRow) -> str:
    if d.delta is None:
        return "—"
    arrow = "↑" if d.delta > 0 else ("↓" if d.delta < 0 else "·")
    good = (d.delta > 0) if d.higher_is_better else (d.delta < 0)
    color = "green" if good else ("red" if d.delta != 0 else "white")
    return f"[{color}]{arrow} {d.delta:+.3f}[/{color}]"


def compare(
    run_id_1: int = typer.Argument(...),
    run_id_2: int = typer.Argument(...),
    fmt: str = typer.Option("table", "--format", "-f", help="table | json | csv"),
) -> None:
    """Show metric deltas (run_id_2 − run_id_1)."""
    a_map, b_map = asyncio.run(_load(run_id_1)), asyncio.run(_load(run_id_2))
    if not a_map and not b_map:
        console.print("[red]No scorecards found for either run.[/red]")
        raise typer.Exit(code=1)
    rows = _delta_rows(a_map, b_map)

    if fmt == "json":
        typer.echo(
            json.dumps(
                [
                    {
                        "variant_id": r.variant_id,
                        "model": r.model,
                        "metric": r.metric,
                        "a": r.a,
                        "b": r.b,
                        "delta": r.delta,
                    }
                    for r in rows
                ],
                indent=2,
            )
        )
        return
    if fmt == "csv":
        w = csv.writer(sys.stdout)
        w.writerow(["variant_id", "model", "metric", "a", "b", "delta"])
        for r in rows:
            w.writerow([r.variant_id, r.model, r.metric, r.a, r.b, r.delta])
        return

    table = Table(title=f"Run {run_id_1} → Run {run_id_2}")
    table.add_column("Variant")
    table.add_column("Model")
    table.add_column("Metric")
    table.add_column(f"Run {run_id_1}", justify="right")
    table.add_column(f"Run {run_id_2}", justify="right")
    table.add_column("Δ", justify="right")
    for r in rows:
        table.add_row(
            str(r.variant_id),
            r.model,
            r.metric,
            _format_value(r.a),
            _format_value(r.b),
            _format_delta(r),
        )
    console.print(table)
