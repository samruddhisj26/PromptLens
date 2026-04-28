"""`promptlens list` — list all tasks."""
import asyncio

import typer
from rich.console import Console
from rich.table import Table
from sqlalchemy import select

from backend.database import SessionLocal
from backend.models import Task

console = Console()


def list_tasks(
    output_format: str = typer.Option("table", "--format", "-f", help="table | json"),
):
    """List all tasks."""
    asyncio.run(_list_async(output_format))


async def _list_async(output_format: str) -> None:
    async with SessionLocal() as session:
        result = await session.execute(select(Task).order_by(Task.created_at.desc()))
        tasks = result.scalars().all()

    if output_format == "json":
        import json
        console.print(
            json.dumps(
                [
                    {
                        "id": t.id,
                        "name": t.name,
                        "models": t.model_list,
                        "created_at": t.created_at.isoformat(),
                    }
                    for t in tasks
                ],
                indent=2,
            )
        )
        return

    table = Table(title=f"Tasks ({len(tasks)})")
    table.add_column("ID", justify="right", style="cyan")
    table.add_column("Name", style="bold")
    table.add_column("Description")
    table.add_column("Models", style="dim")
    table.add_column("Created", style="dim")
    for t in tasks:
        table.add_row(
            str(t.id),
            t.name,
            (t.description or "")[:40],
            ", ".join(t.model_list),
            t.created_at.strftime("%Y-%m-%d %H:%M"),
        )
    console.print(table)
