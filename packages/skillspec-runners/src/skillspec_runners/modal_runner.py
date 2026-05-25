"""ModalRunner — executes scripts as Modal functions.

Requires the `modal` extra.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict
from skillspec.errors import ScriptExecutionError
from skillspec.models import Skill
from skillspec.protocols import Script


class ModalRunnerConfig(BaseModel):
    """Configuration for ModalRunner."""

    model_config = ConfigDict(frozen=True)

    timeout_seconds: float = 120.0
    strategy: Literal["ephemeral", "shared"] = "ephemeral"
    app_name: str = "skillspec"
    images: dict[str, str] = {}
    cpu: float = 1.0
    memory_mb: int = 512


class ModalRunner:
    """Executes scripts via Modal sandboxes."""

    def __init__(self, config: ModalRunnerConfig | None = None) -> None:
        try:
            import modal  # type: ignore[import-not-found]  # noqa: F401
        except ImportError as e:
            raise ImportError(
                "ModalRunner requires the [modal] extra. "
                "Install with: pip install 'skillspec-runners[modal]'"
            ) from e
        self._config = config or ModalRunnerConfig()

    async def __call__(
        self,
        skill: Skill,
        script: Script,
        arguments: dict[str, Any],
    ) -> Any:
        import modal

        script_path: Path | None = getattr(script, "path", None)
        if script_path is None:
            raise ScriptExecutionError(
                skill.frontmatter.name, script.name, "Script has no .path attribute"
            )

        skill_dir = script_path.parent.parent
        stdin_bytes = json.dumps(arguments).encode()

        app = modal.App(self._config.app_name)
        image = modal.Image.debian_slim().pip_install("python3")

        @app.function(  # type: ignore[untyped-decorator]
            image=image,
            timeout=int(self._config.timeout_seconds),
            cpu=self._config.cpu,
            memory=self._config.memory_mb,
        )
        def _run() -> str:
            import subprocess

            result = subprocess.run(
                ["python3", str(script_path)],
                input=stdin_bytes,
                capture_output=True,
                cwd=str(skill_dir),
            )
            if result.returncode != 0:
                raise RuntimeError(result.stderr.decode(errors="replace").strip())
            return result.stdout.decode(errors="replace").strip()

        try:
            with modal.enable_output(), app.run():
                stdout = _run.remote()
        except Exception as e:
            raise ScriptExecutionError(skill.frontmatter.name, script.name, str(e)) from e

        try:
            return json.loads(stdout)
        except json.JSONDecodeError:
            return stdout
