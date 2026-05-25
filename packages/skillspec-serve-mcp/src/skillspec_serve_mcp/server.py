"""Build a FastMCP server from a SkillsProvider.

Tool surface:
  list_skills()
  load_skill(name)
  read_skill_resource(skill_name, resource_name)
  run_skill_script(skill_name, script_name, arguments)

Error handling: every tool catches SkillspecError and re-raises as a
FastMCP tool error with the original message.
"""

from __future__ import annotations

import base64
import json
from typing import Any

from skillspec.errors import SkillspecError
from skillspec.models import BlobContent
from skillspec.provider import SkillsProvider


def build_mcp_server(provider: SkillsProvider, *, name: str = "skillspec") -> Any:
    """Build a FastMCP server backed by the given provider."""
    from fastmcp import FastMCP

    server = FastMCP(name)

    @server.tool()
    async def list_skills() -> list[dict[str, str]]:
        """List available skills (name + description)."""
        summaries = await provider.list_skills()
        return [{"name": s.name, "description": s.description} for s in summaries]

    @server.tool()
    async def load_skill(name: str) -> dict[str, Any]:
        """Load the full body of a skill including resource and script manifests."""
        try:
            skill = await provider.load_skill(name)
        except SkillspecError as e:
            raise ValueError(str(e)) from e
        return {
            "name": skill.frontmatter.name,
            "description": skill.frontmatter.description,
            "content": skill.content,
            "resources": [{"name": r.name, "description": r.description} for r in skill.resources],
            "scripts": [
                {
                    "name": s.name,
                    "description": s.description,
                    "parameters_schema": s.parameters_schema,
                }
                for s in skill.scripts
            ],
        }

    @server.tool()
    async def read_skill_resource(skill_name: str, resource_name: str) -> str:
        """Read a supplementary resource attached to a skill."""
        try:
            content = await provider.read_resource(skill_name, resource_name)
        except SkillspecError as e:
            raise ValueError(str(e)) from e
        if isinstance(content, BlobContent):
            return json.dumps(
                {
                    "type": "blob",
                    "mime_type": content.mime_type,
                    "data": base64.b64encode(content.data).decode(),
                }
            )
        return content.text

    @server.tool()
    async def run_skill_script(
        skill_name: str,
        script_name: str,
        arguments: dict[str, Any] | None = None,
    ) -> Any:
        """Execute a script bundled with a skill."""
        try:
            return await provider.run_script(skill_name, script_name, arguments or {})
        except SkillspecError as e:
            raise ValueError(str(e)) from e

    return server
