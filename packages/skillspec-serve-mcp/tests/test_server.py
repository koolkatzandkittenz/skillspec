"""Tests for the FastMCP server bridge.

Uses FastMCP's in-memory client (Client(server)) to avoid spawning real
processes. Each test wires up a SkillsProvider with InMemorySkillsSource,
hands it to build_mcp_server, and exercises the four tools.
"""

from __future__ import annotations

from typing import Any

import pytest
from skillspec.builder import SkillsProviderBuilder
from skillspec.models import Skill, SkillFrontmatter
from skillspec.provider import SkillsProvider
from skillspec.sources.inline import InlineResource, InlineScript

# Import lazily inside fixtures to allow the test module to load even if
# fastmcp isn't installed; tests then skip on collection.
fastmcp = pytest.importorskip("fastmcp")

from skillspec_serve_mcp import build_mcp_server  # noqa: E402


def _provider() -> SkillsProvider:
    async def handler(a: int = 0, b: int = 0) -> dict[str, Any]:
        return {"sum": a + b}

    skill = Skill(
        frontmatter=SkillFrontmatter(name="math", description="basic math"),
        content="# Math\n\nDo arithmetic.",
        resources=[InlineResource("table content", name="reference")],
        scripts=[InlineScript(handler, name="add")],
        origin="inline:math",
    )
    return SkillsProviderBuilder().add_inline_skills(skill).build()


class TestListSkills:
    async def test_returns_summaries(self) -> None:
        from fastmcp import Client

        server = build_mcp_server(_provider())
        async with Client(server) as client:
            result = await client.call_tool("list_skills", {})
            data = result.data if hasattr(result, "data") else result
            assert any(item["name"] == "math" for item in data)


class TestLoadSkill:
    async def test_returns_full_body(self) -> None:
        from fastmcp import Client

        server = build_mcp_server(_provider())
        async with Client(server) as client:
            result = await client.call_tool("load_skill", {"name": "math"})
            data = result.data if hasattr(result, "data") else result
            assert "# Math" in data["content"]
            assert any(r["name"] == "reference" for r in data["resources"])
            assert any(s["name"] == "add" for s in data["scripts"])

    async def test_missing_skill_is_error(self) -> None:
        from fastmcp import Client
        from fastmcp.exceptions import ToolError

        server = build_mcp_server(_provider())
        async with Client(server) as client:
            with pytest.raises(ToolError):
                await client.call_tool("load_skill", {"name": "nope"})


class TestReadResource:
    async def test_reads_text_resource(self) -> None:
        from fastmcp import Client

        server = build_mcp_server(_provider())
        async with Client(server) as client:
            result = await client.call_tool(
                "read_skill_resource",
                {"skill_name": "math", "resource_name": "reference"},
            )
            data = result.data if hasattr(result, "data") else result
            # text content should be plainly accessible as a string
            assert "table content" in str(data)


class TestRunScript:
    async def test_runs_and_returns_result(self) -> None:
        from fastmcp import Client

        server = build_mcp_server(_provider())
        async with Client(server) as client:
            result = await client.call_tool(
                "run_skill_script",
                {
                    "skill_name": "math",
                    "script_name": "add",
                    "arguments": {"a": 2, "b": 5},
                },
            )
            data = result.data if hasattr(result, "data") else result
            assert data == {"sum": 7}
