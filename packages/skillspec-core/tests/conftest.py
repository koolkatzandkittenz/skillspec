"""Shared pytest fixtures.

These fixtures create on-disk skill layouts in tmp_path so tests can
exercise FileSkillsSource against real files.
"""

from __future__ import annotations

from pathlib import Path
from textwrap import dedent

import pytest
from skillspec.models import (
    BlobContent,
    Skill,
    SkillFrontmatter,
    TextContent,
)


@pytest.fixture
def skill_root(tmp_path: Path) -> Path:
    """Returns an empty directory intended as a skills root."""
    root = tmp_path / "skills"
    root.mkdir()
    return root


@pytest.fixture
def simple_skill_dir(skill_root: Path) -> Path:
    """A minimal valid skill: SKILL.md only, no resources or scripts."""
    skill_dir = skill_root / "greet"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        dedent(
            """\
            ---
            name: greet
            description: Greets the user warmly.
            ---

            # Greeting

            When asked to greet someone, say hello in a friendly way.
            """
        )
    )
    return skill_dir


@pytest.fixture
def full_skill_dir(skill_root: Path) -> Path:
    """A skill with frontmatter extras, references, assets, and a script."""
    skill_dir = skill_root / "pdf-extract"
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(
        dedent(
            """\
            ---
            name: pdf-extract
            description: Extract text from PDF files.
            version: 1.2.0
            license: MIT
            allowed-tools:
              - bash
              - read_file
            ---

            # PDF Extraction

            Use this skill when the user wants text from a PDF.
            """
        )
    )
    (skill_dir / "references").mkdir()
    (skill_dir / "references" / "notes.md").write_text("Reference notes here.")
    (skill_dir / "assets").mkdir()
    (skill_dir / "assets" / "logo.png").write_bytes(b"\x89PNG\r\n\x1a\nfakepng")
    (skill_dir / "scripts").mkdir()
    (skill_dir / "scripts" / "extract.py").write_text("import sys; print('ok')\n")
    return skill_dir


@pytest.fixture
def inline_skill() -> Skill:
    """A Skill constructed in memory with no resources or scripts."""
    return Skill(
        frontmatter=SkillFrontmatter(
            name="echo",
            description="Echoes a message back.",
        ),
        content="# Echo\n\nReturn the input verbatim.",
        origin="inline:test",
    )


@pytest.fixture
def text_content() -> TextContent:
    return TextContent(text="hello world")


@pytest.fixture
def blob_content() -> BlobContent:
    return BlobContent(data=b"\x00\x01\x02", mime_type="application/octet-stream")
