"""skillspec-serve-mcp — expose a SkillsProvider as an MCP server.

build_mcp_server(provider) returns a FastMCP server with four tools:
  - list_skills
  - load_skill
  - read_skill_resource
  - run_skill_script

Plus an optional pre-registered prompt that summarizes available skills
for the LLM at session start.
"""

from skillspec_serve_mcp.server import build_mcp_server

__version__ = "0.0.1"

__all__ = ["__version__", "build_mcp_server"]
