"""PythonRunner — invokes in-process Python callables.

Used primarily for InlineScript. The InlineScript already does its own
invocation, so PythonRunner is mostly a pass-through that exists to
satisfy the ScriptRunner protocol when callers want a uniform interface.

This runner does NOT sandbox. It runs in the host process and trusts the
callable. For untrusted code, use SubprocessRunner or one of the optional
runners.
"""

from __future__ import annotations

import inspect
from typing import Any

from skillspec.errors import ScriptExecutionError
from skillspec.models import Skill
from skillspec.protocols import Script


class PythonRunner:
    """Invokes in-process Python callables."""

    def __init__(self) -> None:
        pass

    async def __call__(
        self,
        skill: Skill,
        script: Script,
        arguments: dict[str, Any],
    ) -> Any:
        handler = getattr(script, "_handler", None) or getattr(script, "handler", None)
        if handler is None:
            raise ScriptExecutionError(
                skill.frontmatter.name, script.name, "Script has no callable handler"
            )
        try:
            result = handler(**arguments)
            if inspect.isawaitable(result):
                result = await result
            return result
        except ScriptExecutionError:
            raise
        except Exception as e:
            raise ScriptExecutionError(skill.frontmatter.name, script.name, str(e)) from e
