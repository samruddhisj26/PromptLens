"""`promptlens init <task-name>` — scaffold task directory + DB row."""
import asyncio
from pathlib import Path

import typer
import yaml
from rich.console import Console
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from backend.config import settings
from backend.database import SessionLocal
from backend.models import Task

console = Console()


SAMPLE_TEMPLATE = """You are a helpful assistant. Answer the following question concisely.

Question: {{input}}

Answer:"""

SAMPLE_CSV = """input,expected_output
What is 2+2?,4
What is the capital of France?,Paris
"""


def init(
    task_name: str = typer.Argument(..., help="Name of the task to scaffold"),
    models: str = typer.Option(
        "claude-3-5-sonnet-20241022", "--models", "-m", help="Comma-separated model IDs"
    ),
    description: str = typer.Option("", "--description", "-d"),
):
    """Scaffold a new task directory and DB row."""
    asyncio.run(_init_async(task_name, models, description))


async def _init_async(task_name: str, models: str, description: str) -> None:
    task_dir: Path = settings.tasks_dir / task_name
    if task_dir.exists():
        console.print(f"[red]Task directory already exists:[/red] {task_dir}")
        raise typer.Exit(code=1)

    model_list = [m.strip() for m in models.split(",") if m.strip()]

    async with SessionLocal() as session:
        existing = await session.execute(select(Task).where(Task.name == task_name))
        if existing.scalar_one_or_none() is not None:
            console.print(f"[red]Task '{task_name}' already exists in DB[/red]")
            raise typer.Exit(code=1)

        task = Task(
            name=task_name,
            description=description or None,
            model_list=model_list,
            eval_criteria=[],
            radar_axes=[],
        )
        session.add(task)
        try:
            await session.commit()
            await session.refresh(task)
        except IntegrityError:
            await session.rollback()
            console.print(f"[red]Failed to create task '{task_name}'[/red]")
            raise typer.Exit(code=1)

    # Scaffold directory
    (task_dir / "variants").mkdir(parents=True)
    (task_dir / "variants" / "variant_1.txt").write_text(SAMPLE_TEMPLATE)
    (task_dir / "testcases.csv").write_text(SAMPLE_CSV)
    (task_dir / "config.yaml").write_text(
        yaml.safe_dump(
            {
                "task_id": task.id,
                "name": task_name,
                "models": model_list,
                "consistency_k": 3,
            },
            sort_keys=False,
        )
    )

    console.print(f"[green]✓[/green] Created task [bold]{task_name}[/bold] (id={task.id})")
    console.print(f"  Directory: {task_dir}")
    console.print(f"  Models:    {', '.join(model_list)}")
    console.print(
        f"\nNext: edit [cyan]{task_dir / 'variants' / 'variant_1.txt'}[/cyan] "
        f"and [cyan]{task_dir / 'testcases.csv'}[/cyan]"
    )
