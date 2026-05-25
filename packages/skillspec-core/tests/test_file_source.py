"""Tests for FileSkillsSource."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from skillspec.errors import SkillValidationError
from skillspec.models import BlobContent, Skill, TextContent
from skillspec.sources.file import FileSkillsSource


class TestDiscovery:
    async def test_finds_simple_skill(self, simple_skill_dir: Path) -> None:
        source = FileSkillsSource([simple_skill_dir.parent])
        skills = await source.list_skills()
        assert len(skills) == 1
        assert skills[0].frontmatter.name == "greet"

    async def test_finds_multiple_skills(self, skill_root: Path) -> None:
        for n in ["a", "b", "c"]:
            d = skill_root / n
            d.mkdir()
            (d / "SKILL.md").write_text(f"---\nname: {n}\ndescription: skill {n}\n---\nbody")
        source = FileSkillsSource([skill_root])
        skills = await source.list_skills()
        assert {s.frontmatter.name for s in skills} == {"a", "b", "c"}

    async def test_ignores_dirs_without_skill_md(self, skill_root: Path) -> None:
        (skill_root / "not-a-skill").mkdir()
        (skill_root / "not-a-skill" / "readme.txt").write_text("hi")
        source = FileSkillsSource([skill_root])
        assert await source.list_skills() == []

    async def test_origin_set(self, simple_skill_dir: Path) -> None:
        source = FileSkillsSource([simple_skill_dir.parent])
        skills = await source.list_skills()
        assert skills[0].origin.startswith("file:")
        assert "greet" in skills[0].origin


class TestValidation:
    async def test_name_must_match_dir(self, skill_root: Path) -> None:
        d = skill_root / "directory-name"
        d.mkdir()
        (d / "SKILL.md").write_text("---\nname: wrong-name\ndescription: y\n---\nbody")
        source = FileSkillsSource([skill_root])
        with pytest.raises(SkillValidationError):
            await source.list_skills()


class TestResourcesAndScripts:
    async def test_discovers_references_and_assets(self, full_skill_dir: Path) -> None:
        source = FileSkillsSource([full_skill_dir.parent])
        skills = await source.list_skills()
        skill = skills[0]
        names = {r.name for r in skill.resources}
        assert "notes" in names
        assert "logo" in names

    async def test_text_resource_returns_text_content(self, full_skill_dir: Path) -> None:
        source = FileSkillsSource([full_skill_dir.parent])
        skill = (await source.list_skills())[0]
        notes = next(r for r in skill.resources if r.name == "notes")
        content = await notes.read()
        assert isinstance(content, TextContent)
        assert "Reference notes" in content.text

    async def test_binary_resource_returns_blob_content(self, full_skill_dir: Path) -> None:
        source = FileSkillsSource([full_skill_dir.parent])
        skill = (await source.list_skills())[0]
        logo = next(r for r in skill.resources if r.name == "logo")
        content = await logo.read()
        assert isinstance(content, BlobContent)
        assert content.mime_type == "image/png"

    async def test_discovers_scripts(self, full_skill_dir: Path) -> None:
        async def runner(skill: Skill, script: Any, arguments: dict[str, Any]) -> Any:
            return "ran"

        source = FileSkillsSource([full_skill_dir.parent], script_runner=runner)
        skills = await source.list_skills()
        skill = skills[0]
        assert {s.name for s in skill.scripts} == {"extract"}

    async def test_script_invokes_runner(self, full_skill_dir: Path) -> None:
        calls: list[tuple[str, str]] = []

        async def runner(skill: Skill, script: Any, arguments: dict[str, Any]) -> Any:
            calls.append((skill.frontmatter.name, script.name))
            return {"ok": True}

        source = FileSkillsSource([full_skill_dir.parent], script_runner=runner)
        skill = (await source.list_skills())[0]
        result = await skill.scripts[0].run(skill, {"x": 1})
        assert result == {"ok": True}
        assert calls == [("pdf-extract", "extract")]


class TestSecurity:
    async def test_rejects_symlink_outside_skill(self, skill_root: Path, tmp_path: Path) -> None:
        """A symlinked resource pointing outside the skill dir must be excluded
        or cause a validation error."""
        outside = tmp_path / "outside.txt"
        outside.write_text("secret")
        skill_dir = skill_root / "evil"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_text("---\nname: evil\ndescription: x\n---\nbody")
        (skill_dir / "references").mkdir()
        try:
            (skill_dir / "references" / "leak").symlink_to(outside)
        except (OSError, NotImplementedError):
            pytest.skip("Symlinks not supported on this platform")

        source = FileSkillsSource([skill_root])
        skills = await source.list_skills()
        # Either the resource is excluded, or list_skills raises.
        if skills:
            names = {r.name for r in skills[0].resources}
            assert "leak" not in names
