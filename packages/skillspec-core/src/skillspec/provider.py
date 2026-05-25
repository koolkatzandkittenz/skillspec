"""SkillsProvider — the orchestrator.

This is the only object an agent interacts with. It wraps a single
SkillsSource and exposes the four progressive-disclosure operations:

    list_skills      -> [(name, description), ...]     Stage 1: discovery
    load_skill       -> Skill                          Stage 2: activation
    read_resource    -> ResourceContent                Stage 3a: read
    run_script       -> Any                            Stage 3b: run

The provider is deliberately thin. ALL policy lives in the source it wraps.

ERROR CONTRACT:
  - list_skills:    propagates whatever the source raises.
  - load_skill:     raises SkillNotFoundError if name absent.
  - read_resource:  raises SkillNotFoundError, then ResourceNotFoundError.
  - run_script:     raises SkillNotFoundError, then ResourceNotFoundError,
                    wraps script-raised exceptions in ScriptExecutionError.
"""

from __future__ import annotations

from typing import Any, cast

from skillspec.errors import (
    ApprovalDeniedError,
    ResourceNotFoundError,
    ScriptExecutionError,
    SkillNotFoundError,
)
from skillspec.models import ResourceContent, Skill, SkillSummary
from skillspec.protocols import SkillsSource


class SkillsProvider:
    """Wraps a SkillsSource and exposes progressive-disclosure operations."""

    def __init__(self, source: SkillsSource) -> None:
        self._source = source

    async def list_skills(self) -> list[SkillSummary]:
        """Stage 1: return name + description for every skill the source exposes."""
        skills = await self._source.list_skills()
        return [
            SkillSummary(name=s.frontmatter.name, description=s.frontmatter.description)
            for s in skills
        ]

    async def load_skill(self, name: str) -> Skill:
        """Stage 2: return the full Skill matching `name`.

        Raises:
            SkillNotFoundError: if no skill with that name exists.
        """
        skills = await self._source.list_skills()
        for skill in skills:
            if skill.frontmatter.name == name:
                return skill
        raise SkillNotFoundError(name)

    async def read_resource(self, skill_name: str, resource_name: str) -> ResourceContent:
        """Stage 3a: read a supplementary resource.

        Raises:
            SkillNotFoundError: if skill_name is not present.
            ResourceNotFoundError: if resource_name is not on the skill.
        """
        skill = await self.load_skill(skill_name)
        for resource in skill.resources:
            if resource.name == resource_name:
                return cast(ResourceContent, await resource.read())
        raise ResourceNotFoundError(skill_name, resource_name)

    async def run_script(
        self,
        skill_name: str,
        script_name: str,
        arguments: dict[str, Any],
    ) -> Any:
        """Stage 3b: execute a bundled script.

        Raises:
            SkillNotFoundError: if skill_name is not present.
            ResourceNotFoundError: if script_name is not on the skill.
            ScriptExecutionError: wraps exceptions raised by script.run().
        """
        skill = await self.load_skill(skill_name)
        for script in skill.scripts:
            if script.name == script_name:
                try:
                    return await script.run(skill, arguments)
                except (
                    SkillNotFoundError,
                    ResourceNotFoundError,
                    ScriptExecutionError,
                    ApprovalDeniedError,
                ):
                    raise
                except Exception as e:
                    raise ScriptExecutionError(skill_name, script_name, str(e)) from e
        raise ResourceNotFoundError(skill_name, script_name)
