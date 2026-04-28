"""`promptlens run <task-name>` — execute an evaluation run with a Rich live display."""
from __future__ import annotations

import asyncio
import typer
from rich.console import Console
from rich.live import Live
from rich.progress import BarColumn, MofNCompleteColumn, Progress, TextColumn, TimeElapsedColumn
from rich.table import Table
from sqlalchemy import select

from backend.database import SessionLocal
from backend.models import PromptVariant, Run, RunStatus, Scorecard, Task
from backend.models import TestCase as TestCaseModel
from backend.services.evaluation import RunRequest, execute_run

console = Console()


def run(
    task_name: str = typer.Argument(..., help="Task name (as created with `init`)"),
    models: str = typer.Option("", "--models", "-m", help="Comma-separated model IDs (default: task's model_list)"),
    variants: str = typer.Option("all", "--variants", "-v", help="Comma-separated variant names or 'all'"),
    consistency_k: int = typer.Option(3, "--consistency-k", "-k", ge=1, le=10),
    watch: bool = typer.Option(True, "--watch/--no-watch", help="Stream live progress"),
):
    """Run evaluation for a task and print a scorecard."""
    asyncio.run(_run_async(task_name, models, variants, consistency_k, watch))


async def _run_async(
    task_name: str,
    models_str: str,
    variants_str: str,
    consistency_k: int,
    watch: bool,
) -> None:
    async with SessionLocal() as s:
        task = (await s.execute(select(Task).where(Task.name == task_name))).scalar_one_or_none()
        if task is None:
            console.print(f"[red]Task '{task_name}' not found.[/red]")
            raise typer.Exit(code=1)

        model_list = [m.strip() for m in models_str.split(",") if m.strip()] or task.model_list
        if not model_list:
            console.print("[red]No models configured.[/red]")
            raise typer.Exit(code=1)

        # Resolve variants
        all_variants = (
            await s.execute(
                select(PromptVariant).where(PromptVariant.task_id == task.id, PromptVariant.is_active.is_(True))
            )
        ).scalars().all()
        if variants_str == "all":
            variant_ids = [v.id for v in all_variants]
        else:
            names = {n.strip() for n in variants_str.split(",")}
            variant_ids = [v.id for v in all_variants if v.name in names]
        if not variant_ids:
            console.print("[red]No matching active variants found.[/red]")
            raise typer.Exit(code=1)

        tc_ids = [
            r[0]
            for r in (
                await s.execute(select(TestCaseModel.id).where(TestCaseModel.task_id == task.id))
            ).all()
        ]
        if not tc_ids:
            console.print("[red]No test cases found — upload a CSV first.[/red]")
            raise typer.Exit(code=1)

        run = Run(task_id=task.id, status=RunStatus.PENDING)
        s.add(run)
        await s.commit()
        await s.refresh(run)
        run_id = run.id

    console.print(f"[bold]Task:[/bold] {task_name}  "
                  f"[bold]Models:[/bold] {', '.join(model_list)}  "
                  f"[bold]Variants:[/bold] {len(variant_ids)}  "
                  f"[bold]Test cases:[/bold] {len(tc_ids)}")

    request = RunRequest(
        run_id=run_id,
        task_id=task.id,
        models=model_list,
        variant_ids=variant_ids,
        test_case_ids=tc_ids,
        consistency_k=consistency_k,
    )

    if watch:
        progress = Progress(
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            MofNCompleteColumn(),
            TimeElapsedColumn(),
            console=console,
        )
        total = len(variant_ids) * len(model_list) * len(tc_ids) * consistency_k
        ptask = progress.add_task("Evaluating…", total=total)

        async def _track():
            completed = 0
            while True:
                await asyncio.sleep(0.3)
                async with SessionLocal() as s2:
                    r = await s2.get(Run, run_id)
                    if r and r.status in (RunStatus.COMPLETED, RunStatus.FAILED, RunStatus.CANCELLED):
                        progress.update(ptask, completed=total)
                        return r.status
                    # Count results written so far
                    from sqlalchemy import func
                    from backend.models import RunResult
                    cnt = (await s2.execute(
                        select(func.count()).where(RunResult.run_id == run_id)
                    )).scalar_one()
                    progress.update(ptask, completed=cnt * consistency_k)

        with Live(progress, console=console, refresh_per_second=4):
            run_task = asyncio.create_task(execute_run(request, SessionLocal))
            status = await _track()
            await run_task
    else:
        await execute_run(request, SessionLocal)
        async with SessionLocal() as s:
            r = await s.get(Run, run_id)
            status = r.status if r else RunStatus.FAILED

    # Print scorecard table
    async with SessionLocal() as s:
        final_run = await s.get(Run, run_id)
        scorecards = (
            await s.execute(select(Scorecard).where(Scorecard.run_id == run_id))
        ).scalars().all()

    if final_run and final_run.status == RunStatus.FAILED:
        console.print(f"\n[red]Run failed:[/red] {final_run.error_message}")
        raise typer.Exit(code=1)

    if not scorecards:
        console.print("\n[yellow]No scorecards produced.[/yellow]")
        return

    table = Table(title=f"Scorecard — Run #{run_id}", show_lines=False)
    table.add_column("Variant", style="bold")
    table.add_column("Model", style="dim")
    table.add_column("Accuracy", justify="right")
    table.add_column("Consistency", justify="right")
    table.add_column("Cost ($)", justify="right")
    table.add_column("Latency", justify="right")
    table.add_column("Samples", justify="right")

    for sc in scorecards:
        acc = sc.accuracy
        acc_str = f"{acc * 100:.1f}%" if acc is not None else "—"
        acc_style = "green" if (acc or 0) >= 0.8 else "yellow" if (acc or 0) >= 0.5 else "red"
        table.add_row(
            f"v{sc.variant_id}",
            sc.model.replace("claude-", ""),
            f"[{acc_style}]{acc_str}[/{acc_style}]",
            f"{sc.semantic_consistency:.3f}" if sc.semantic_consistency is not None else "—",
            f"${sc.token_cost_usd:.4f}" if sc.token_cost_usd is not None else "—",
            f"{sc.avg_latency_ms:.0f}ms" if sc.avg_latency_ms is not None else "—",
            str(sc.sample_count),
        )

    console.print()
    console.print(table)
    console.print(f"\n[green]✓ Run #{run_id} completed[/green]  "
                  f"View details: [cyan]promptlens serve[/cyan] → runs/{run_id}")
