"""In-memory and inline skill primitives.

InMemorySkillsSource: holds a fixed list of Skill objects in memory.
InlineResource: a Resource backed by a static value or sync/async callable.
InlineScript: a Script backed by a sync/async callable.

These are used by:
  - The builder's add_inline_skills().
  - Tests, which need to construct skills without touching disk.
  - The HttpSkillsSource (which materializes remote skills as in-memory).
"""

from __future__ import annotations

import inspect
from collections.abc import Callable
from typing import Any

from skillspec.models import BlobContent, ResourceContent, Skill, TextContent


class InMemorySkillsSource:
    """Holds a fixed list of Skill objects.

    The constructor takes the skills directly; list_skills returns the same
    list (defensive-copied) on every call.
    """

    def __init__(self, skills: list[Skill]) -> None:
        self._skills = list(skills)

    async def list_skills(self) -> list[Skill]:
        return list(self._skills)


class InlineResource:
    """A Resource backed by a static value, a sync callable, or an async callable.

    The constructor accepts:
      - A ResourceContent instance (returned as-is).
      - A str (wrapped in TextContent).
      - A bytes (requires explicit mime_type; wrapped in BlobContent).
      - A Callable[[], ResourceContent | str | bytes] (sync or async),
        invoked on each read().
    """

    def __init__(
        self,
        value: ResourceContent | str | bytes | Callable[[], Any],
        name: str,
        description: str | None = None,
        *,
        mime_type: str | None = None,
    ) -> None:
        if isinstance(value, bytes) and mime_type is None:
            raise ValueError("mime_type is required when value is bytes")
        self.name = name
        self.description = description
        self._value = value
        self._mime_type = mime_type

    async def read(self) -> ResourceContent:
        value = self._value
        if callable(value):
            result = value()
            if inspect.isawaitable(result):
                result = await result
            value = result

        if isinstance(value, (TextContent, BlobContent)):
            return value
        if isinstance(value, str):
            return TextContent(text=value)
        if isinstance(value, bytes):
            return BlobContent(data=value, mime_type=self._mime_type or "application/octet-stream")
        # Fallback: coerce to string
        return TextContent(text=str(value))


class InlineScript:
    """A Script backed by a sync or async callable.

    `parameters_schema` may be supplied explicitly. If None, it is left as
    None and the caller may supply it.
    """

    def __init__(
        self,
        handler: Callable[..., Any],
        name: str,
        description: str | None = None,
        *,
        parameters_schema: dict[str, Any] | None = None,
    ) -> None:
        self.name = name
        self.description = description
        self.parameters_schema = parameters_schema
        self._handler = handler

    async def run(self, skill: Skill, arguments: dict[str, Any]) -> Any:
        """Invoke the handler with **arguments."""
        result = self._handler(**arguments)
        if inspect.isawaitable(result):
            result = await result
        return result
