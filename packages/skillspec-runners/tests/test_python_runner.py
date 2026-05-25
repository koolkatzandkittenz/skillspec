"""Tests for PythonRunner."""

from __future__ import annotations

from typing import Any

import pytest
from skillspec.errors import ScriptExecutionError
from skillspec.models import Skill, SkillFrontmatter
from skillspec.sources.inline import InlineScript
from skillspec_runners import PythonRunner


def _skill() -> Skill:
    return Skill(
        frontmatter=SkillFrontmatter(name="x", description="d"),
        content="body",
        origin="inline:x",
    )


class TestPythonRunner:
    async def test_invokes_sync_handler(self) -> None:
        def add(a: int, b: int) -> int:
            return a + b

        script = InlineScript(add, name="add")
        runner = PythonRunner()
        result = await runner(_skill(), script, {"a": 2, "b": 3})
        assert result == 5

    async def test_invokes_async_handler(self) -> None:
        async def echo(msg: str) -> str:
            return msg

        script = InlineScript(echo, name="echo")
        runner = PythonRunner()
        result = await runner(_skill(), script, {"msg": "hi"})
        assert result == "hi"

    async def test_wraps_exceptions(self) -> None:
        def bad(**kwargs: Any) -> Any:
            raise ValueError("boom")

        script = InlineScript(bad, name="bad")
        runner = PythonRunner()
        with pytest.raises(ScriptExecutionError) as exc_info:
            await runner(_skill(), script, {})
        assert isinstance(exc_info.value.__cause__, ValueError)
