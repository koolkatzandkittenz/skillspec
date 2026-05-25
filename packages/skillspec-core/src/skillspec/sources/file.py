"""FileSkillsSource — discovers skills from filesystem directories.

Layout expected:

    skills_root/
    ├── skill-one/
    │   ├── SKILL.md
    │   ├── scripts/
    │   │   └── do_thing.py
    │   ├── references/
    │   │   └── notes.md
    │   └── assets/
    │       └── logo.png
    └── skill-two/
        └── SKILL.md

Discovery rules:
  - Scan immediate subdirectories of each `skill_path` (up to depth 2).
  - A directory is a skill iff it contains a SKILL.md file.
  - The skill name (from frontmatter) MUST equal the directory name. If not,
    raise SkillValidationError including both names.
  - Files under `scripts/` become FileScript instances. Files under
    `references/` and `assets/` become FileResource instances.
  - Resource and script `name` attributes are the filename without extension.
  - MIME types for resources: detected via mimetypes.guess_type; text/* and
    application/json -> TextContent; everything else -> BlobContent.

Security:
  - Symlinks pointing outside the skill directory must be rejected.
  - Path traversal (`../`) in script/resource names must be rejected.

Script execution:
  - Each FileScript carries a reference to a ScriptRunner supplied to this
    source. If no runner is supplied, file scripts raise NotImplementedError
    on run().
"""

from __future__ import annotations

import mimetypes
from pathlib import Path
from typing import Any

from skillspec.errors import SkillValidationError
from skillspec.models import BlobContent, ResourceContent, Skill, TextContent
from skillspec.parser import parse_skill_md
from skillspec.protocols import ScriptRunner

_DEFAULT_SCRIPT_EXTENSIONS = {".py", ".sh", ".js", ".ts"}


def _is_text_mime(mime: str | None) -> bool:
    if mime is None:
        return True
    return mime.startswith("text/") or mime == "application/json"


class FileResource:
    """A Resource backed by a file on disk."""

    def __init__(self, path: Path, name: str, description: str | None = None) -> None:
        self.name = name
        self.description = description
        self._path = path

    async def read(self) -> ResourceContent:
        mime, _ = mimetypes.guess_type(str(self._path))
        if _is_text_mime(mime):
            text = self._path.read_text(errors="replace")
            return TextContent(text=text, mime_type=mime or "text/plain")
        else:
            data = self._path.read_bytes()
            return BlobContent(data=data, mime_type=mime or "application/octet-stream")


class FileScript:
    """A Script backed by a file on disk, executed via a ScriptRunner."""

    def __init__(
        self,
        path: Path,
        name: str,
        description: str | None = None,
        *,
        parameters_schema: dict[str, Any] | None = None,
        runner: ScriptRunner | None = None,
    ) -> None:
        self.name = name
        self.description = description
        self.parameters_schema = parameters_schema
        self.path = path
        self._runner = runner

    async def run(self, skill: Skill, arguments: dict[str, Any]) -> Any:
        if self._runner is None:
            raise NotImplementedError(
                f"No ScriptRunner configured for skill {skill.frontmatter.name!r}; "
                "supply a script_runner when constructing FileSkillsSource."
            )
        return await self._runner(skill, self, arguments)


def _is_safe_path(base: Path, target: Path) -> bool:
    """Return True if target is inside base (resolves symlinks)."""
    try:
        target.resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


class FileSkillsSource:
    """Discovers SKILL.md-based skills from one or more filesystem paths."""

    def __init__(
        self,
        skill_paths: list[str | Path],
        script_runner: ScriptRunner | None = None,
        *,
        allowed_resource_extensions: set[str] | None = None,
        allowed_script_extensions: set[str] | None = None,
    ) -> None:
        self._skill_paths = [Path(p) for p in skill_paths]
        self._runner = script_runner
        self._allowed_resource_extensions = allowed_resource_extensions
        self._allowed_script_extensions = (
            allowed_script_extensions
            if allowed_script_extensions is not None
            else _DEFAULT_SCRIPT_EXTENSIONS
        )

    async def list_skills(self) -> list[Skill]:
        skills: list[Skill] = []
        for root in self._skill_paths:
            for entry in sorted(root.iterdir()):
                if not entry.is_dir():
                    continue
                skill_md = entry / "SKILL.md"
                if not skill_md.exists():
                    continue
                skills.append(self._load_skill(entry, skill_md))
        return skills

    def _load_skill(self, skill_dir: Path, skill_md: Path) -> Skill:
        text = skill_md.read_text()
        frontmatter, body = parse_skill_md(text)

        if frontmatter.name != skill_dir.name:
            raise SkillValidationError(
                f"Skill name {frontmatter.name!r} does not match directory name {skill_dir.name!r}"
            )

        resources: list[Any] = []
        for subdir in ("references", "assets"):
            resource_dir = skill_dir / subdir
            if resource_dir.is_dir():
                for f in sorted(resource_dir.iterdir()):
                    if not f.is_file():
                        continue
                    if not _is_safe_path(skill_dir, f):
                        continue
                    ext = f.suffix.lower()
                    if (
                        self._allowed_resource_extensions is not None
                        and ext not in self._allowed_resource_extensions
                    ):
                        continue
                    resources.append(FileResource(f, name=f.stem))

        scripts: list[Any] = []
        scripts_dir = skill_dir / "scripts"
        if scripts_dir.is_dir():
            for f in sorted(scripts_dir.iterdir()):
                if not f.is_file():
                    continue
                if not _is_safe_path(skill_dir, f):
                    continue
                ext = f.suffix.lower()
                if ext not in self._allowed_script_extensions:
                    continue
                scripts.append(FileScript(f, name=f.stem, runner=self._runner))

        return Skill(
            frontmatter=frontmatter,
            content=body,
            resources=resources,
            scripts=scripts,
            origin=f"file:{skill_dir}",
        )
