"""Tests for the six decorator sources."""

from __future__ import annotations

import asyncio
from typing import Any

import pytest
from skillspec.errors import ApprovalDeniedError
from skillspec.models import Approval, Skill, SkillFrontmatter
from skillspec.sources.decorators import (
    AggregatingSkillsSource,
    ApprovalSkillsSource,
    AuditingSkillsSource,
    CachingSkillsSource,
    DeduplicatingSkillsSource,
    FilteringSkillsSource,
)
from skillspec.sources.inline import (
    InlineScript,
    InMemorySkillsSource,
)


def _skill(name: str, origin: str = "test", *, with_script: bool = False) -> Skill:
    scripts: list[Any] = []
    if with_script:

        async def h(**k: Any) -> dict[str, Any]:
            return {"args": k}

        scripts.append(InlineScript(h, name="do"))
    return Skill(
        frontmatter=SkillFrontmatter(name=name, description=f"d-{name}"),
        content="body",
        scripts=scripts,
        origin=f"inline:{origin}/{name}",
    )


class TestAggregating:
    async def test_merges_in_order(self) -> None:
        a = InMemorySkillsSource([_skill("a1"), _skill("a2")])
        b = InMemorySkillsSource([_skill("b1")])
        agg = AggregatingSkillsSource([a, b])
        skills = await agg.list_skills()
        assert [s.frontmatter.name for s in skills] == ["a1", "a2", "b1"]


class TestFiltering:
    async def test_predicate_excludes(self) -> None:
        src = InMemorySkillsSource([_skill("public"), _skill("internal-x")])
        filt = FilteringSkillsSource(
            src, predicate=lambda s: not s.frontmatter.name.startswith("internal-")
        )
        skills = await filt.list_skills()
        assert [s.frontmatter.name for s in skills] == ["public"]


class TestCaching:
    async def test_load_once_caches(self) -> None:
        call_count = 0

        class Counting:
            async def list_skills(self) -> list[Skill]:
                nonlocal call_count
                call_count += 1
                return [_skill("a")]

        cached = CachingSkillsSource(Counting(), ttl_seconds=None)
        await cached.list_skills()
        await cached.list_skills()
        assert call_count == 1

    async def test_ttl_refreshes(self) -> None:
        call_count = 0

        class Counting:
            async def list_skills(self) -> list[Skill]:
                nonlocal call_count
                call_count += 1
                return [_skill("a")]

        cached = CachingSkillsSource(Counting(), ttl_seconds=0.05)
        await cached.list_skills()
        await asyncio.sleep(0.1)
        await cached.list_skills()
        assert call_count == 2


class TestDeduplicating:
    async def test_first_wins(self) -> None:
        a = InMemorySkillsSource([_skill("dup", origin="A"), _skill("unique")])
        b = InMemorySkillsSource([_skill("dup", origin="B")])
        agg = AggregatingSkillsSource([a, b])
        dedup = DeduplicatingSkillsSource(agg)
        skills = await dedup.list_skills()
        names = [s.frontmatter.name for s in skills]
        assert names.count("dup") == 1
        dup = next(s for s in skills if s.frontmatter.name == "dup")
        assert "A" in dup.origin  # first wins

    async def test_case_insensitive(self) -> None:
        a = InMemorySkillsSource([_skill("Dup")])
        b = InMemorySkillsSource([_skill("dup"), _skill("DUP")])
        dedup = DeduplicatingSkillsSource(AggregatingSkillsSource([a, b]))
        skills = await dedup.list_skills()
        assert len(skills) == 1


class TestApproval:
    async def test_allow_passes_through(self) -> None:
        async def callback(skill: Skill, script: Any, args: dict[str, Any]) -> Approval:
            return Approval.allow()

        src = InMemorySkillsSource([_skill("a", with_script=True)])
        gated = ApprovalSkillsSource(src, callback)
        skill = (await gated.list_skills())[0]
        result = await skill.scripts[0].run(skill, {"x": 1})
        assert result == {"args": {"x": 1}}

    async def test_deny_raises(self) -> None:
        async def callback(skill: Skill, script: Any, args: dict[str, Any]) -> Approval:
            return Approval.deny("nope")

        src = InMemorySkillsSource([_skill("a", with_script=True)])
        gated = ApprovalSkillsSource(src, callback)
        skill = (await gated.list_skills())[0]
        with pytest.raises(ApprovalDeniedError):
            await skill.scripts[0].run(skill, {"x": 1})

    async def test_modify_substitutes_arguments(self) -> None:
        async def callback(skill: Skill, script: Any, args: dict[str, Any]) -> Approval:
            return Approval.modify({"x": 999})

        src = InMemorySkillsSource([_skill("a", with_script=True)])
        gated = ApprovalSkillsSource(src, callback)
        skill = (await gated.list_skills())[0]
        result = await skill.scripts[0].run(skill, {"x": 1})
        assert result == {"args": {"x": 999}}


class TestAuditing:
    async def test_emits_list_event(self) -> None:
        events: list[tuple[str, dict[str, Any]]] = []

        src = InMemorySkillsSource([_skill("a"), _skill("b")])
        audited = AuditingSkillsSource(
            src, emitter=lambda name, fields: events.append((name, fields))
        )
        await audited.list_skills()
        list_events = [e for e in events if e[0] == "skillspec.list_skills"]
        assert len(list_events) == 1
        assert list_events[0][1]["count"] == 2

    async def test_emits_script_event(self) -> None:
        events: list[tuple[str, dict[str, Any]]] = []

        src = InMemorySkillsSource([_skill("a", with_script=True)])
        audited = AuditingSkillsSource(
            src, emitter=lambda name, fields: events.append((name, fields))
        )
        skill = (await audited.list_skills())[0]
        await skill.scripts[0].run(skill, {"x": 1})
        run_events = [e for e in events if e[0] == "skillspec.script.run"]
        assert len(run_events) == 1
        assert run_events[0][1]["script_name"] == "do"
        assert run_events[0][1]["ok"] is True


class TestComposition:
    """Decorators must compose without leaking state across layers."""

    async def test_filter_then_dedupe(self) -> None:
        a = InMemorySkillsSource([_skill("keep"), _skill("internal-skip")])
        b = InMemorySkillsSource([_skill("keep"), _skill("other")])
        composed = FilteringSkillsSource(
            DeduplicatingSkillsSource(AggregatingSkillsSource([a, b])),
            predicate=lambda s: not s.frontmatter.name.startswith("internal-"),
        )
        names = {s.frontmatter.name for s in await composed.list_skills()}
        assert names == {"keep", "other"}
