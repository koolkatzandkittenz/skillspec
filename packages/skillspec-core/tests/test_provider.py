"""Tests for SkillsProvider."""

from __future__ import annotations

from typing import Any

import pytest
from skillspec.errors import (
    ResourceNotFoundError,
    ScriptExecutionError,
    SkillNotFoundError,
)
from skillspec.models import Skill, SkillFrontmatter, TextContent
from skillspec.provider import SkillsProvider
from skillspec.sources.inline import (
    InlineResource,
    InlineScript,
    InMemorySkillsSource,
)


def _make_skill(
    name: str = "x", *, with_resource: bool = False, with_script: bool = False
) -> Skill:
    resources: list[Any] = []
    scripts: list[Any] = []
    if with_resource:
        resources.append(InlineResource("hello", name="greeting"))
    if with_script:

        async def handler(**kwargs: Any) -> dict[str, Any]:
            return {"got": kwargs}

        scripts.append(InlineScript(handler, name="do"))
    return Skill(
        frontmatter=SkillFrontmatter(name=name, description=f"desc of {name}"),
        content=f"# {name}\nbody",
        resources=resources,
        scripts=scripts,
        origin=f"inline:{name}",
    )


class TestListSkills:
    async def test_returns_summaries(self) -> None:
        src = InMemorySkillsSource([_make_skill("a"), _make_skill("b")])
        provider = SkillsProvider(src)
        summaries = await provider.list_skills()
        assert {s.name for s in summaries} == {"a", "b"}
        assert all(s.description for s in summaries)

    async def test_returns_summary_type_not_full_skill(self) -> None:
        """Discovery must not leak the full skill body."""
        src = InMemorySkillsSource([_make_skill("a")])
        provider = SkillsProvider(src)
        summaries = await provider.list_skills()
        assert not hasattr(summaries[0], "content")


class TestLoadSkill:
    async def test_returns_full_skill(self) -> None:
        src = InMemorySkillsSource([_make_skill("a")])
        provider = SkillsProvider(src)
        skill = await provider.load_skill("a")
        assert skill.frontmatter.name == "a"
        assert "body" in skill.content

    async def test_missing_raises(self) -> None:
        src = InMemorySkillsSource([_make_skill("a")])
        provider = SkillsProvider(src)
        with pytest.raises(SkillNotFoundError):
            await provider.load_skill("nope")


class TestReadResource:
    async def test_reads_text_content(self) -> None:
        src = InMemorySkillsSource([_make_skill("a", with_resource=True)])
        provider = SkillsProvider(src)
        content = await provider.read_resource("a", "greeting")
        assert isinstance(content, TextContent)
        assert content.text == "hello"

    async def test_missing_skill_raises(self) -> None:
        src = InMemorySkillsSource([_make_skill("a", with_resource=True)])
        provider = SkillsProvider(src)
        with pytest.raises(SkillNotFoundError):
            await provider.read_resource("nope", "greeting")

    async def test_missing_resource_raises(self) -> None:
        src = InMemorySkillsSource([_make_skill("a", with_resource=True)])
        provider = SkillsProvider(src)
        with pytest.raises(ResourceNotFoundError):
            await provider.read_resource("a", "nope")


class TestRunScript:
    async def test_runs_and_returns_result(self) -> None:
        src = InMemorySkillsSource([_make_skill("a", with_script=True)])
        provider = SkillsProvider(src)
        result = await provider.run_script("a", "do", {"x": 1})
        assert result == {"got": {"x": 1}}

    async def test_missing_skill_raises(self) -> None:
        src = InMemorySkillsSource([_make_skill("a", with_script=True)])
        provider = SkillsProvider(src)
        with pytest.raises(SkillNotFoundError):
            await provider.run_script("nope", "do", {})

    async def test_missing_script_raises(self) -> None:
        src = InMemorySkillsSource([_make_skill("a", with_script=True)])
        provider = SkillsProvider(src)
        with pytest.raises(ResourceNotFoundError):
            await provider.run_script("a", "nope", {})

    async def test_script_exception_wrapped(self) -> None:
        async def bad(**kwargs: Any) -> Any:
            raise ValueError("boom")

        skill = Skill(
            frontmatter=SkillFrontmatter(name="a", description="d"),
            content="body",
            scripts=[InlineScript(bad, name="bad")],
            origin="inline:a",
        )
        provider = SkillsProvider(InMemorySkillsSource([skill]))
        with pytest.raises(ScriptExecutionError) as exc_info:
            await provider.run_script("a", "bad", {})
        assert isinstance(exc_info.value.__cause__, ValueError)
