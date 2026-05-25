"""Tests for InMemorySkillsSource, InlineResource, InlineScript."""

from __future__ import annotations

import pytest
from skillspec.models import (
    BlobContent,
    Skill,
    SkillFrontmatter,
    TextContent,
)
from skillspec.sources.inline import (
    InlineResource,
    InlineScript,
    InMemorySkillsSource,
)


class TestInMemorySkillsSource:
    async def test_returns_provided_skills(self) -> None:
        s = Skill(
            frontmatter=SkillFrontmatter(name="a", description="d"),
            content="body",
            origin="inline:test",
        )
        src = InMemorySkillsSource([s])
        result = await src.list_skills()
        assert len(result) == 1
        assert result[0].frontmatter.name == "a"

    async def test_returns_defensive_copy(self) -> None:
        """Mutating the returned list should not affect later calls."""
        s = Skill(
            frontmatter=SkillFrontmatter(name="a", description="d"),
            content="body",
            origin="inline:test",
        )
        src = InMemorySkillsSource([s])
        first = await src.list_skills()
        first.clear()
        second = await src.list_skills()
        assert len(second) == 1


class TestInlineResource:
    async def test_from_string(self) -> None:
        r = InlineResource("hello", name="greeting")
        content = await r.read()
        assert isinstance(content, TextContent)
        assert content.text == "hello"

    async def test_from_bytes_requires_mime_type(self) -> None:
        r = InlineResource(b"\x00\x01", name="data", mime_type="application/octet-stream")
        content = await r.read()
        assert isinstance(content, BlobContent)
        assert content.data == b"\x00\x01"

    async def test_from_bytes_without_mime_raises(self) -> None:
        with pytest.raises((ValueError, TypeError)):
            InlineResource(b"\x00", name="data")

    async def test_from_resource_content_passthrough(self) -> None:
        r = InlineResource(
            TextContent(text="hi", mime_type="text/markdown"),
            name="x",
        )
        content = await r.read()
        assert isinstance(content, TextContent)
        assert content.mime_type == "text/markdown"

    async def test_from_sync_callable(self) -> None:
        r = InlineResource(lambda: "computed", name="x")
        content = await r.read()
        assert isinstance(content, TextContent)
        assert content.text == "computed"

    async def test_from_async_callable(self) -> None:
        async def fetch() -> str:
            return "async-computed"

        r = InlineResource(fetch, name="x")
        content = await r.read()
        assert isinstance(content, TextContent)
        assert content.text == "async-computed"


class TestInlineScript:
    async def test_sync_handler(self) -> None:
        def add(a: int, b: int) -> int:
            return a + b

        script = InlineScript(add, name="add")
        skill = Skill(
            frontmatter=SkillFrontmatter(name="x", description="d"),
            content="body",
            origin="inline:x",
        )
        result = await script.run(skill, {"a": 2, "b": 3})
        assert result == 5

    async def test_async_handler(self) -> None:
        async def echo(msg: str) -> str:
            return msg

        script = InlineScript(echo, name="echo")
        skill = Skill(
            frontmatter=SkillFrontmatter(name="x", description="d"),
            content="body",
            origin="inline:x",
        )
        result = await script.run(skill, {"msg": "hi"})
        assert result == "hi"

    async def test_parameters_schema_optional(self) -> None:
        script = InlineScript(lambda: None, name="x")
        # No assertion that it's auto-derived; just that None is permitted.
        assert script.parameters_schema is None or isinstance(script.parameters_schema, dict)

    async def test_parameters_schema_explicit(self) -> None:
        schema = {"type": "object", "properties": {"a": {"type": "integer"}}}
        script = InlineScript(lambda: None, name="x", parameters_schema=schema)
        assert script.parameters_schema == schema
