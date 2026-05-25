"""Conformance tests: progressive disclosure.

Validates that the entire stack honors the three-stage agentskills.io
contract regardless of which source/decorators/runners are in play.

Mark `conformance` so these can be run independently:
    uv run pytest -m conformance
"""

from __future__ import annotations

from pathlib import Path

import pytest
from skillspec.builder import SkillsProviderBuilder
from skillspec.errors import SkillNotFoundError

FIXTURES = Path(__file__).parent / "fixtures"

pytestmark = pytest.mark.conformance


@pytest.fixture
def provider():
    return SkillsProviderBuilder().add_file_source(FIXTURES).build()


class TestStage1Discovery:
    """list_skills must return only name + description."""

    async def test_returns_summaries(self, provider) -> None:
        summaries = await provider.list_skills()
        names = {s.name for s in summaries}
        assert "valid-skill" in names
        assert "binary_skill" in names

    async def test_summary_has_no_content(self, provider) -> None:
        summaries = await provider.list_skills()
        for s in summaries:
            assert not hasattr(s, "content")
            assert not hasattr(s, "resources")
            assert not hasattr(s, "scripts")


class TestStage2Activation:
    """load_skill must return the full body and manifests."""

    async def test_full_body_returned(self, provider) -> None:
        skill = await provider.load_skill("valid-skill")
        assert "# Valid Skill" in skill.content
        assert skill.frontmatter.version == "1.0.0"

    async def test_resources_advertised(self, provider) -> None:
        skill = await provider.load_skill("valid-skill")
        names = {r.name for r in skill.resources}
        # Spec layout: references/ and assets/ both contribute resources.
        assert "notes" in names
        assert "data" in names
        assert "icon" in names

    async def test_scripts_advertised(self, provider) -> None:
        skill = await provider.load_skill("valid-skill")
        names = {s.name for s in skill.scripts}
        assert "compute" in names

    async def test_unknown_skill_raises(self, provider) -> None:
        with pytest.raises(SkillNotFoundError):
            await provider.load_skill("does-not-exist")
