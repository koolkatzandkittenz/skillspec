"""Tests for the OpenAI Responses adapter.

Uses dict-shaped Response objects matching the openai SDK's structure.
No real API calls.
"""

from __future__ import annotations

import json
from typing import Any

from skillspec.builder import SkillsProviderBuilder
from skillspec.models import Skill, SkillFrontmatter
from skillspec.provider import SkillsProvider
from skillspec.sources.inline import InlineResource, InlineScript
from skillspec_serve_openai import (
    build_system_prompt_addendum,
    build_tool_bundle,
    dispatch,
    dispatch_function_call,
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

    def test_each_has_function_type(self) -> None:
        tools = build_tool_bundle(_provider())
        for t in tools:
            assert t["type"] == "function"
            assert "parameters" in t

    def test_run_script_has_required_params(self) -> None:
        tools = build_tool_bundle(_provider())
        run = next(t for t in tools if t["name"] == "run_skill_script")
        required = run["parameters"].get("required", [])
        assert "skill_name" in required
        assert "script_name" in required


class TestSystemPromptAddendum:
    async def test_lists_skill(self) -> None:
        addendum = await build_system_prompt_addendum(_provider())
        assert "math" in addendum


class TestDispatchFunctionCall:
    async def test_list_skills(self) -> None:
        output = await dispatch_function_call(_provider(), "list_skills", {})
        assert "math" in output

    async def test_load_skill(self) -> None:
        output = await dispatch_function_call(_provider(), "load_skill", {"name": "math"})
        assert "# Math" in output

    async def test_run_script(self) -> None:
        output = await dispatch_function_call(
            _provider(),
            "run_skill_script",
            {"skill_name": "math", "script_name": "add", "arguments": {"a": 4, "b": 5}},
        )
        # Result should be parseable; could be JSON-encoded
        try:
            data = json.loads(output)
            assert data == {"sum": 9}
        except json.JSONDecodeError:
            assert "9" in output

    async def test_error_returns_structured_error(self) -> None:
        output = await dispatch_function_call(_provider(), "load_skill", {"name": "nope"})
        # Errors come back as JSON with an error key
        try:
            data = json.loads(output)
            assert "error" in data
        except json.JSONDecodeError:
            assert "error" in output.lower() or "not found" in output.lower()


class TestDispatch:
    async def test_no_function_call_returns_empty(self) -> None:
        response = {
            "output": [{"type": "message", "content": [{"type": "output_text", "text": "hi"}]}]
        }
        results = await dispatch(_provider(), response)
        assert results == []

    async def test_single_function_call(self) -> None:
        response = {
            "output": [
                {
                    "type": "function_call",
                    "call_id": "call_1",
                    "name": "list_skills",
                    "arguments": "{}",
                }
            ]
        }
        results = await dispatch(_provider(), response)
        assert len(results) == 1
        assert results[0]["type"] == "function_call_output"
        assert results[0]["call_id"] == "call_1"
        assert "math" in results[0]["output"]

    async def test_multiple_function_calls(self) -> None:
        response = {
            "output": [
                {
                    "type": "function_call",
                    "call_id": "c1",
                    "name": "list_skills",
                    "arguments": "{}",
                },
                {
                    "type": "function_call",
                    "call_id": "c2",
                    "name": "load_skill",
                    "arguments": '{"name": "math"}',
                },
            ]
        }
        results = await dispatch(_provider(), response)
        assert {r["call_id"] for r in results} == {"c1", "c2"}
