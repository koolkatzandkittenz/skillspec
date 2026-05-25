"""Top-level CLI app.

Commands:
  list <path>    - List skills under PATH
  validate <path> - Validate SKILL.md files under PATH
  show <path> <name> - Show a skill's content
  run <path> <name> <script> [--arg KEY=VALUE ...] [--json STR]
  serve mcp <path> [--name NAME] - Serve via MCP over stdio
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import Any

import typer
from rich.console import Console
from rich.table import Table

app = typer.Typer(
    name="skillspec",
    help="Command-line interface for skillspec.",
    no_args_is_help=True,
)

console = Console()


def _run_async(coro: Any) -> Any:
    return asyncio.run(coro)


@app.command("list")
def list_skills(
    path: Path = typer.Argument(..., exists=True, file_okay=False, dir_okay=True),
) -> None:
    """List skills found under PATH."""
    from skillspec.builder import SkillsProviderBuilder

    provider = SkillsProviderBuilder().add_file_source(path).build()

    async def _list() -> None:
        summaries = await provider.list_skills()
        if not summaries:
            console.print("[yellow]No skills found.[/yellow]")
            raise typer.Exit(1)
        table = Table(title="Skills", show_header=True)
        table.add_column("Name")
        table.add_column("Description")
        for s in summaries:
            table.add_row(s.name, s.description)
        console.print(table)

    _run_async(_list())


@app.command("validate")
def validate(
    path: Path = typer.Argument(..., exists=True, file_okay=False, dir_okay=True),
) -> None:
    """Validate SKILL.md files under PATH. Exit non-zero on any failure."""
    from skillspec.builder import SkillsProviderBuilder
    from skillspec.errors import SkillspecError

    async def _validate() -> None:
        try:
            provider = SkillsProviderBuilder().add_file_source(path).build()
            await provider.list_skills()
            console.print("[green]All skills valid.[/green]")
        except SkillspecError as e:
            console.print(f"[red]Validation error:[/red] {e}")
            raise typer.Exit(1) from None

    _run_async(_validate())


@app.command("show")
def show(
    path: Path = typer.Argument(..., exists=True, file_okay=False, dir_okay=True),
    name: str = typer.Argument(..., help="Skill name."),
) -> None:
    """Show a skill's frontmatter and rendered content."""
    from rich.markdown import Markdown
    from skillspec.builder import SkillsProviderBuilder
    from skillspec.errors import SkillNotFoundError

    async def _show() -> None:
        provider = SkillsProviderBuilder().add_file_source(path).build()
        try:
            skill = await provider.load_skill(name)
        except SkillNotFoundError as e:
            console.print(f"[red]Error:[/red] {e}")
            raise typer.Exit(1) from None

        table = Table(title=f"Skill: {skill.frontmatter.name}", show_header=False)
        table.add_column("Field")
        table.add_column("Value")
        table.add_row("name", skill.frontmatter.name)
        table.add_row("description", skill.frontmatter.description)
        if skill.frontmatter.version:
            table.add_row("version", skill.frontmatter.version)
        console.print(table)
        console.print(Markdown(skill.content))

    _run_async(_show())


@app.command("run")
def run(
    path: Path = typer.Argument(..., exists=True, file_okay=False, dir_okay=True),
    name: str = typer.Argument(..., help="Skill name."),
    script: str = typer.Argument(..., help="Script name."),
    arg: list[str] = typer.Option([], "--arg", help="Arguments as KEY=VALUE. Repeatable."),
    json_args: str | None = typer.Option(
        None, "--json", help="Arguments as a JSON object (overrides --arg)."
    ),
) -> None:
    """Execute a script bundled with a skill."""
    from skillspec.builder import SkillsProviderBuilder
    from skillspec.errors import SkillspecError
    from skillspec_runners import SubprocessRunner

    async def _run() -> None:
        provider = (
            SkillsProviderBuilder().add_file_source(path, script_runner=SubprocessRunner()).build()
        )

        if json_args is not None:
            arguments: dict[str, Any] = json.loads(json_args)
        else:
            arguments = {}
            for pair in arg:
                if "=" not in pair:
                    console.print(f"[red]Invalid --arg:[/red] {pair!r} (expected KEY=VALUE)")
                    raise typer.Exit(1)
                key, _, value = pair.partition("=")
                try:
                    arguments[key] = json.loads(value)
                except json.JSONDecodeError:
                    arguments[key] = value

        try:
            result = await provider.run_script(name, script, arguments)
            print(json.dumps(result))
        except SkillspecError as e:
            console.print(f"[red]Error:[/red] {e}")
            raise typer.Exit(1) from None

    _run_async(_run())


serve_app = typer.Typer(help="Run a serving surface.")
app.add_typer(serve_app, name="serve")


@serve_app.command("mcp")
def serve_mcp(
    path: Path = typer.Argument(..., exists=True, file_okay=False, dir_okay=True),
    name: str = typer.Option("skillspec", "--name", help="MCP server name."),
) -> None:
    """Serve skills via MCP over stdio."""
    try:
        from skillspec_serve_mcp import build_mcp_server
    except ImportError:
        console.print(
            "[red]skillspec-serve-mcp is not installed.[/red] "
            "Install with: pip install 'skillspec-cli[mcp]'"
        )
        raise typer.Exit(1) from None

    from skillspec.builder import SkillsProviderBuilder

    provider = SkillsProviderBuilder().add_file_source(path).build()
    server = build_mcp_server(provider, name=name)
    server.run()


if __name__ == "__main__":
    app()
