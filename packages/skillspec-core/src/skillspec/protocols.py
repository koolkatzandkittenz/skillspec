"""Protocol definitions for the four extensibility points.

These are runtime-checkable Protocols so duck-typed implementations work
without inheriting from a base class. Implementations should still inherit
the convenience base classes in skillspec.sources where possible.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any, Protocol, runtime_checkable

if TYPE_CHECKING:
    from skillspec.models import ResourceContent, Skill


@runtime_checkable
class Resource(Protocol):
    """A supplementary file or value bundled with a skill.

    Implementations may read lazily; `read` is async to support remote sources.
    """

    name: str
    description: str | None

    async def read(self) -> ResourceContent: ...


@runtime_checkable
class Script(Protocol):
    """An executable action bundled with a skill.

    `parameters_schema` is an optional JSON Schema dict describing the
    arguments. When present, serving surfaces should advertise it to the
    model. When None, the script accepts a free-form dict.
    """

    name: str
    description: str | None
    parameters_schema: dict[str, Any] | None

    async def run(self, skill: Skill, arguments: dict[str, Any]) -> Any: ...


@runtime_checkable
class SkillsSource(Protocol):
    """Discovers skills from some origin.

    list_skills() is called by the provider on every invocation by default;
    wrap in CachingSkillsSource to memoize.
    """

    async def list_skills(self) -> list[Skill]: ...


@runtime_checkable
class ScriptRunner(Protocol):
    """Executes a file-based script in some sandbox.

    The runner is passed the owning skill (for working-directory resolution),
    the script (for the file path), and the model-supplied arguments. It
    returns whatever the script produces, typically a JSON-serializable value.
    """

    async def __call__(
        self,
        skill: Skill,
        script: Script,
        arguments: dict[str, Any],
    ) -> Any: ...
