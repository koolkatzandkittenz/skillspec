"""Conformance tests: decorator composition.

Exercises a full stack: file source + inline source + dedupe + filter +
audit + cache, then runs progressive disclosure through it.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from skillspec.builder import SkillsProviderBuilder
from skillspec.models import Skill, SkillFrontmatter

FIXTURES = Path(__file__).parent / "fixtures"

pytestmark = pytest.mark.conformance


def _inline_skill(name: str) -> Skill:
    return Skill(
        frontmatter=SkillFrontmatter(name=name, description=f"d-{name}"),
        content=f"# {name}",
        origin=f"inline:{name}",
    )


class TestFullComposition:
    async def test_all_decorators_compose(self) -> None:
        events: list[tuple[str, dict[str, Any]]] = []

        provider = (
            SkillsProviderBuilder()
            .add_file_source(FIXTURES)
            .add_inline_skills(_inline_skill("extra"), _inline_skill("internal-secret"))
            .with_filter(lambda s: not s.frontmatter.name.startswith("internal-"))
            .with_deduplication()
            .with_audit(lambda n, f: events.append((n, f)))
            .with_cache()
            .build()
        )

        summaries = await provider.list_skills()
        names = {s.name for s in summaries}

        # File source contributes valid-skill + binary_skill.
        # Inline adds 'extra' (kept) and 'internal-secret' (filtered out).
        assert "valid-skill" in names
        assert "binary_skill" in names
        assert "extra" in names
        assert "internal-secret" not in names

        # Audit emitter saw the list event.
        assert any(name == "skillspec.list_skills" for name, _ in events)

        # Cache hit: second call shouldn't re-invoke source listing.
        events_before = len([e for e in events if e[0] == "skillspec.list_skills"])
        await provider.list_skills()
        events_after = len([e for e in events if e[0] == "skillspec.list_skills"])
        # Audit wraps the inner source, but cache wraps audit, so the cached
        # second call does NOT re-emit. (See builder composition order.)
        assert events_after == events_before
