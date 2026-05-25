"""Exception hierarchy for skillspec.

All exceptions inherit from SkillspecError so callers can catch broadly.
"""

from __future__ import annotations


class SkillspecError(Exception):
    """Base for all skillspec-raised exceptions."""


class SkillValidationError(SkillspecError):
    """Raised when a SKILL.md file or frontmatter fails validation."""


class SkillNotFoundError(SkillspecError):
    """Raised when a requested skill name is not present in the provider."""

    def __init__(self, name: str) -> None:
        super().__init__(f"Skill not found: {name!r}")
        self.name = name


class ResourceNotFoundError(SkillspecError):
    """Raised when a requested resource name is not present on the skill."""

    def __init__(self, skill_name: str, resource_name: str) -> None:
        super().__init__(f"Resource {resource_name!r} not found on skill {skill_name!r}")
        self.skill_name = skill_name
        self.resource_name = resource_name


class ScriptExecutionError(SkillspecError):
    """Raised when a script fails during execution.

    Wraps the underlying exception in `__cause__`.
    """

    def __init__(self, skill_name: str, script_name: str, message: str) -> None:
        super().__init__(f"Script {script_name!r} on skill {skill_name!r} failed: {message}")
        self.skill_name = skill_name
        self.script_name = script_name


class ApprovalDeniedError(SkillspecError):
    """Raised when an approval callback denies a script execution."""

    def __init__(self, skill_name: str, script_name: str, reason: str | None) -> None:
        msg = f"Script {script_name!r} on skill {skill_name!r} denied by approval"
        if reason:
            msg += f": {reason}"
        super().__init__(msg)
        self.skill_name = skill_name
        self.script_name = script_name
        self.reason = reason
