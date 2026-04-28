"""`promptlens serve` — start FastAPI + optionally open the frontend."""
import typer
import uvicorn
from rich.console import Console

console = Console()


def serve(
    port: int = typer.Option(8000, "--port", "-p"),
    host: str = typer.Option("127.0.0.1", "--host"),
    reload: bool = typer.Option(False, "--reload"),
    open_browser: bool = typer.Option(True, "--open/--no-open"),
):
    """Start the PromptLens API server (and open the web UI by default)."""
    url = f"http://{host}:{port}"
    if open_browser:
        import threading
        import webbrowser
        # Give uvicorn a moment to bind before opening the browser
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()

    console.print(f"[bold green]PromptLens[/bold green] listening at [cyan]{url}[/cyan]")
    console.print(f"  API docs → [dim]{url}/docs[/dim]")
    uvicorn.run("backend.main:app", host=host, port=port, reload=reload)
