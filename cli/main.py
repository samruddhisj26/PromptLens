import typer

from cli.commands import compare_cmd, init_cmd, list_cmd, run_cmd, serve_cmd

app = typer.Typer(
    name="promptlens",
    help="Prompt engineering evaluation framework",
    no_args_is_help=True,
)

app.command("init")(init_cmd.init)
app.command("list")(list_cmd.list_tasks)
app.command("serve")(serve_cmd.serve)
app.command("compare")(compare_cmd.compare)
app.command("run")(run_cmd.run)


if __name__ == "__main__":
    app()
