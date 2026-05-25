"""SKILL.md frontmatter parser.

Format: a SKILL.md file begins with a YAML block delimited by `---` lines,
followed by Markdown content. Example:

    ---
    name: pdf-extract
    description: Extract text from PDFs
    version: 1.0.0
    allowed-tools: [bash, read_file]
    ---

    # PDF Extraction

    Use this skill when...

The parser must:
  1. Detect the frontmatter block (between the first two `---` lines).
  2. Parse it as YAML and validate against SkillFrontmatter.
  3. Return both the frontmatter and the remaining content (the Markdown body
     with leading/trailing whitespace stripped).
  4. Raise SkillValidationError for: missing frontmatter, invalid YAML,
     missing required fields, or empty content.

Skill name MUST match the parent directory name when loaded from filesystem.
That check is the FileSkillsSource's responsibility, not the parser's.
"""

from __future__ import annotations

import yaml  # type: ignore[import-untyped]
from pydantic import ValidationError

from skillspec.errors import SkillValidationError
from skillspec.models import SkillFrontmatter


def parse_skill_md(text: str) -> tuple[SkillFrontmatter, str]:
    """Parse a SKILL.md document.

    Args:
        text: Raw contents of a SKILL.md file.

    Returns:
        (frontmatter, body) where body is the Markdown content with no
        leading/trailing whitespace.

    Raises:
        SkillValidationError: If frontmatter is missing, malformed, or
            fails validation. The error message should identify the cause.
    """
    lines = text.splitlines()
    if not lines or lines[0].rstrip() != "---":
        raise SkillValidationError("SKILL.md must begin with a '---' frontmatter delimiter")

    # Find closing ---
    end_idx = None
    for i, line in enumerate(lines[1:], start=1):
        if line.rstrip() == "---":
            end_idx = i
            break

    if end_idx is None:
        raise SkillValidationError("SKILL.md frontmatter is not closed with a '---' delimiter")

    yaml_text = "\n".join(lines[1:end_idx])
    try:
        data = yaml.safe_load(yaml_text)
    except yaml.YAMLError as e:
        raise SkillValidationError(f"Invalid YAML in frontmatter: {e}") from e

    if not isinstance(data, dict):
        raise SkillValidationError("Frontmatter must be a YAML mapping")

    try:
        frontmatter = SkillFrontmatter.model_validate(data)
    except ValidationError as e:
        raise SkillValidationError(f"Frontmatter validation failed: {e}") from e

    body = "\n".join(lines[end_idx + 1 :]).strip()
    return frontmatter, body
