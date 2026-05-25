"""Tests for skillspec.parser.parse_skill_md."""

from __future__ import annotations

from textwrap import dedent

import pytest
from skillspec.errors import SkillValidationError
from skillspec.parser import parse_skill_md


class TestParseSkillMd:
    def test_minimal_valid(self) -> None:
        text = dedent(
            """\
            ---
            name: greet
            description: Greets the user.
            ---

            # Greeting
            Say hi.
            """
        )
        fm, body = parse_skill_md(text)
        assert fm.name == "greet"
        assert fm.description == "Greets the user."
        assert body.startswith("# Greeting")
        assert "Say hi." in body
        assert not body.startswith("\n")
        assert not body.endswith("\n")

    def test_with_extras(self) -> None:
        text = dedent(
            """\
            ---
            name: pdf
            description: PDFs.
            version: 1.0.0
            license: MIT
            allowed-tools:
              - bash
            ---
            Body.
            """
        )
        fm, _body = parse_skill_md(text)
        assert fm.version == "1.0.0"
        assert fm.license == "MIT"
        assert fm.allowed_tools == ["bash"]

    def test_missing_frontmatter_raises(self) -> None:
        with pytest.raises(SkillValidationError):
            parse_skill_md("# Just a markdown doc\nNo frontmatter.")

    def test_unclosed_frontmatter_raises(self) -> None:
        text = "---\nname: x\ndescription: y\n# never closed"
        with pytest.raises(SkillValidationError):
            parse_skill_md(text)

    def test_invalid_yaml_raises(self) -> None:
        text = "---\nname: x\ndescription: y\nbad: [unclosed\n---\nbody"
        with pytest.raises(SkillValidationError):
            parse_skill_md(text)

    def test_missing_name_raises(self) -> None:
        text = "---\ndescription: y\n---\nbody"
        with pytest.raises(SkillValidationError):
            parse_skill_md(text)

    def test_missing_description_raises(self) -> None:
        text = "---\nname: x\n---\nbody"
        with pytest.raises(SkillValidationError):
            parse_skill_md(text)

    def test_empty_body_allowed(self) -> None:
        """Empty body is unusual but not invalid per spec."""
        text = "---\nname: x\ndescription: y\n---\n"
        fm, body = parse_skill_md(text)
        assert fm.name == "x"
        assert body == ""
