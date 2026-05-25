"""Tests for SkillsProviderBuilder."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from skillspec.builder import SkillsProviderBuilder
from skillspec.errors import ApprovalDeniedError
from skillspec.models import Approval, Skill, SkillFrontmatter
from skillspec.provider import SkillsProvider


def _skill(name: str) -> Skill:
    return Skill(
        frontmatter=SkillFrontmatter(name=name, description=f"d-{name}"),
        content="body",
        origin=f"inline:{name}",
    )


class TestBuilder:
    async def test_inline_only(self) -> None:
        provider = SkillsProviderBuilder().add_inline_skills(_skill("a"), _skill("b")).build()
        assert isinstance(provider, SkillsProvider)
        names = {s.name for s in await provider.list_skills()}
        assert names == {"a", "b"}

    async def test_file_plus_inline(self, simple_skill_dir: Path) -> None:
        provider = (
            SkillsProviderBuilder()
            .add_file_source(simple_skill_dir.parent)
            .add_inline_skills(_skill("inline"))
            .build()
        )
        names = {s.name for s in await provider.list_skills()}
        assert names == {"greet", "inline"}

    async def test_filter(self) -> None:
        provider = (
            SkillsProviderBuilder()
            .add_inline_skills(_skill("public"), _skill("internal-x"))
            .with_filter(lambda s: not s.frontmatter.name.startswith("internal-"))
            .build()
        )
        names = {s.name for s in await provider.list_skills()}
        assert names == {"public"}

    async def test_deduplication(self) -> None:
        provider = (
            SkillsProviderBuilder()
            .add_inline_skills(_skill("a"))
            .add_inline_skills(_skill("a"))
            .with_deduplication()
            .build()
        )
        summaries = await provider.list_skills()
        assert len(summaries) == 1

    async def test_approval(self) -> None:
        from skillspec.sources.inline import InlineScript

        async def h(**k: Any) -> Any:
            return "ran"

        skill_with_script = Skill(
            frontmatter=SkillFrontmatter(name="x", description="d"),
            content="body",
            scripts=[InlineScript(h, name="s")],
            origin="inline:x",
        )

        async def deny(skill: Skill, script: Any, args: dict[str, Any]) -> Approval:
            return Approval.deny("test")

        provider = (
            SkillsProviderBuilder().add_inline_skills(skill_with_script).with_approval(deny).build()
        )
        with pytest.raises(ApprovalDeniedError):
            await provider.run_script("x", "s", {})

    async def test_cache_outermost(self) -> None:
        """Cache must wrap dedupe/filter/approval/audit, not the other way."""
        call_count = 0

        class CountingSource:
            async def list_skills(self) -> list[Skill]:
                nonlocal call_count
                call_count += 1
                return [_skill("a")]

        provider = (
            SkillsProviderBuilder()
            .add_source(CountingSource())
            .with_filter(lambda s: True)
            .with_cache()
            .build()
        )
        await provider.list_skills()
        await provider.list_skills()
        assert call_count == 1
