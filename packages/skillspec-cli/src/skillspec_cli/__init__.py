"""skillspec-cli — Typer-based command-line interface.

Entry point: `skillspec` (installed as a console script).

Commands:
    skillspec list <path>             List skills found in a directory
    skillspec validate <path>         Validate SKILL.md files
    skillspec show <path> <name>      Show a skill's full content
    skillspec run <path> <name> <script>  Execute a script
    skillspec serve mcp <path>        Launch a FastMCP stdio server
"""

from skillspec_cli.main import app

__version__ = "0.0.1"

__all__ = ["__version__", "app"]
