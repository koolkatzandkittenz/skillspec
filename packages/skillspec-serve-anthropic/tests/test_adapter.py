"""Tests for the Anthropic Messages adapter.

The adapter is tested with hand-built dict-shaped responses that match
the anthropic SDK's Message object shape. No real API calls are made.
"""

from __future__ import annotations

from typing import Any

from skillspec.builder import SkillsProviderBuilder
from skillspec.models import Skill, SkillFrontmatter
from skillspec.provider import SkillsProvider
from skillspec.sources.inline import InlineResource, InlineScript
from skillspec_serve_anthropic import (
    build_system_prompt_addendum,
    build_tool_bundle,
    dispatch,
    dispatch_tool_use,
)


def _provider() -> SkillsProvider:
    async def add(a: int = 0, b: int = 0) -> dict[str, Any]:
        return {"sum": a + b}

    skill = Skill(
        frontmatter=SkillFrontmatter(name="math", description="basic math"),
        content="# Math",
        resources=[InlineResource("table", name="reference")],
        scripts=[InlineScript(add, name="add")],
        origin="inline:math",
    )
    return SkillsProviderBuilder().add_inline_skills(skill).build()


class TestToolBundle:
    def test_has_four_tools(self) -> None:
        tools = build_tool_bundle(_provider())
        names = {t["name"] for t in tools}
        assert names == {
            "list_skills",
            "load_skill",
            "read_skill_resource",
            "run_skill_script",
        }

    def test_each_has_input_schema(self) -> None:
        tools = build_tool_bundle(_provider())
        for t in tools:
            assert "input_schema" in t
            assert t["input_schema"]["type"] == "object"

    def test_load_skill_requires_name(self) -> None:
        tools = build_tool_bundle(_provider())
        load = next(t for t in tools if t["name"] == "load_skill")
        assert "name" in load["input_schema"].get("required", [])


class TestSystemPromptAddendum:
    async def test_lists_each_skill(self) -> None:
        addendum = await build_system_prompt_addendum(_provider())
        assert "math" in addendum
        assert "basic math" in addendum


class TestDispatchToolUse:
    async def test_list_skills(self) -> None:
        result = await dispatch_tool_use(_provider(), "list_skills", {})
        assert isinstance(result, list)
        rendered = str(result)
        assert "math" in rendered

    async def test_load_skill(self) -> None:
        result = await dispatch_tool_use(_provider(), "load_skill", {"name": "math"})
        rendered = str(result)
        assert "# Math" in rendered

    async def test_read_resource(self) -> None:
        result = await dispatch_tool_use(
            _provider(),
            "read_skill_resource",
            {"skill_name": "math", "resource_name": "reference"},
        )
        rendered = str(result)
        assert "table" in rendered

    async def test_run_script(self) -> None:
        result = await dispatch_tool_use(
            _provider(),
            "run_skill_script",
            {"skill_name": "math", "script_name": "add", "arguments": {"a": 1, "b": 2}},
        )
        rendered = str(result)
        assert "3" in rendered

    async def test_missing_skill_returns_error_content(self) -> None:
        # Errors should come back as text blocks, not raise.
        # The caller decides is_error based on signaling we provide;
        # for this adapter test we just check that we get something
        # describing the failure.
        result = await dispatch_tool_use(_provider(), "load_skill", {"name": "nope"})
        rendered = str(result).lower()
        assert "not found" in rendered or "error" in rendered


class TestDispatch:
    async def test_no_tool_use_returns_empty(self) -> None:
        response = {
            "id": "msg_1",
            "role": "assistant",
            "content": [{"type": "text", "text": "no tools here"}],
        }
        results = await dispatch(_provider(), response)
        assert results == []

    async def test_single_tool_use(self) -> None:
        response = {
            "id": "msg_1",
            "role": "assistant",
            "content": [
                {
                    "type": "tool_use",
                    "id": "toolu_1",
                    "name": "list_skills",
                    "input": {},
                }
            ],
        }
        results = await dispatch(_provider(), response)
        assert len(results) == 1
        assert results[0]["type"] == "tool_result"
        assert results[0]["tool_use_id"] == "toolu_1"
        assert results[0].get("is_error", False) is False

    async def test_error_marked(self) -> None:
        response = {
            "id": "msg_1",
            "role": "assistant",
            "content": [
                {
                    "type": "tool_use",
                    "id": "toolu_1",
                    "name": "load_skill",
                    "input": {"name": "nope"},
                }
            ],
        }
        results = await dispatch(_provider(), response)
        assert len(results) == 1
        assert results[0]["is_error"] is True

    async def test_multiple_tool_uses(self) -> None:
        response = {
            "id": "msg_1",
            "role": "assistant",
            "content": [
                {"type": "tool_use", "id": "t1", "name": "list_skills", "input": {}},
                {
                    "type": "tool_use",
                    "id": "t2",
                    "name": "load_skill",
                    "input": {"name": "math"},
                },
            ],
        }
        results = await dispatch(_provider(), response)
        assert len(results) == 2
        assert {r["tool_use_id"] for r in results} == {"t1", "t2"}
