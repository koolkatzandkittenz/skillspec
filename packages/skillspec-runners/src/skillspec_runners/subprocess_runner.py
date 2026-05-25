"""SubprocessRunner — executes file-based scripts as local subprocesses.

Conforms to the ScriptRunner protocol:
    async def __call__(skill, script, arguments) -> Any

Execution model:
  1. Resolve the script file path from `script.path`.
  2. Determine the interpreter from the file extension.
  3. Serialize `arguments` to JSON and pass via stdin.
  4. Run with a working directory equal to the skill's directory.
  5. Apply the configured timeout; on timeout raise SubprocessTimeoutError.
  6. Capture stdout/stderr. JSON stdout -> parsed; else returned as string.
  7. On non-zero exit, raise ScriptExecutionError with stderr.

Cross-platform: uses anyio.run_process.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

import anyio
from pydantic import BaseModel, ConfigDict
from skillspec.errors import ScriptExecutionError, SkillspecError
from skillspec.models import Skill
from skillspec.protocols import Script

_DEFAULT_INTERPRETERS: dict[str, list[str]] = {
    ".py": [sys.executable],
    ".sh": ["/bin/sh"],
    ".js": ["node"],
    ".ts": ["npx", "tsx"],
}

_SAFE_ENV_KEYS = {"PATH", "HOME", "LANG", "LC_ALL"}


class SubprocessTimeoutError(SkillspecError):
    """Raised when a subprocess exceeds its configured timeout."""

    def __init__(self, skill_name: str, script_name: str, timeout_seconds: float) -> None:
        super().__init__(
            f"Script {script_name!r} on skill {skill_name!r} timed out after {timeout_seconds}s"
        )
        self.skill_name = skill_name
        self.script_name = script_name
        self.timeout_seconds = timeout_seconds


class SubprocessRunnerConfig(BaseModel):
    """Configuration for SubprocessRunner."""

    model_config = ConfigDict(frozen=True)

    timeout_seconds: float = 30.0
    extra_env: dict[str, str] = {}
    extra_env_allowlist: list[str] = []
    interpreters: dict[str, list[str]] = {}


class SubprocessRunner:
    """Executes file-based scripts as local subprocesses."""

    def __init__(self, config: SubprocessRunnerConfig | None = None) -> None:
        self._config = config or SubprocessRunnerConfig()

    def _get_interpreter(self, path: Path) -> list[str]:
        ext = path.suffix.lower()
        merged = {**_DEFAULT_INTERPRETERS, **self._config.interpreters}
        if ext not in merged:
            raise ValueError(
                f"No interpreter configured for script extension {ext!r}. Known: {list(merged)}"
            )
        return merged[ext]

    def _build_env(self, skill_name: str, script_name: str) -> dict[str, str]:
        import os

        env: dict[str, str] = {}
        for k in _SAFE_ENV_KEYS:
            if k in os.environ:
                env[k] = os.environ[k]
        for k in self._config.extra_env_allowlist:
            if k in os.environ:
                env[k] = os.environ[k]
        env.update(self._config.extra_env)
        env["SKILLSPEC_SKILL_NAME"] = skill_name
        env["SKILLSPEC_SCRIPT_NAME"] = script_name
        return env

    async def __call__(
        self,
        skill: Skill,
        script: Script,
        arguments: dict[str, Any],
    ) -> Any:
        script_path: Path | None = getattr(script, "path", None)
        if script_path is None:
            raise ScriptExecutionError(
                skill.frontmatter.name, script.name, "Script has no .path attribute"
            )

        interpreter = self._get_interpreter(script_path)
        cmd = [*interpreter, str(script_path)]
        stdin_bytes = json.dumps(arguments).encode()
        env = self._build_env(skill.frontmatter.name, script.name)
        cwd = str(script_path.parent.parent)

        try:
            with anyio.fail_after(self._config.timeout_seconds):
                result = await anyio.run_process(
                    cmd,
                    input=stdin_bytes,
                    env=env,
                    cwd=cwd,
                    check=False,
                )
        except TimeoutError as e:
            raise SubprocessTimeoutError(
                skill.frontmatter.name, script.name, self._config.timeout_seconds
            ) from e

        if result.returncode != 0:
            stderr = result.stderr.decode(errors="replace").strip()
            raise ScriptExecutionError(skill.frontmatter.name, script.name, stderr)

        stdout = result.stdout.decode(errors="replace").strip()
        try:
            return json.loads(stdout)
        except json.JSONDecodeError:
            return stdout
