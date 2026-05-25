"""DockerRunner — executes file-based scripts inside a fresh container per run.

Requires the `docker` extra (the docker Python SDK).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict
from skillspec.errors import ScriptExecutionError
from skillspec.models import Skill
from skillspec.protocols import Script

_DEFAULT_IMAGES: dict[str, str] = {
    ".py": "python:3.12-slim",
    ".sh": "alpine:3",
    ".js": "node:20-alpine",
    ".ts": "node:20-alpine",
}

_DEFAULT_COMMANDS: dict[str, list[str]] = {
    ".py": ["python"],
    ".sh": ["/bin/sh"],
    ".js": ["node"],
    ".ts": ["npx", "tsx"],
}


class DockerRunnerConfig(BaseModel):
    """Configuration for DockerRunner."""

    model_config = ConfigDict(frozen=True)

    timeout_seconds: float = 60.0
    memory_limit: str = "256m"
    cpu_limit: float = 1.0
    network_mode: str = "none"
    read_only: bool = True
    drop_all_capabilities: bool = True
    run_as_uid: int = 1000
    images: dict[str, str] = {}
    extra_env: dict[str, str] = {}


class DockerRunner:
    """Executes scripts inside short-lived Docker containers."""

    def __init__(self, config: DockerRunnerConfig | None = None) -> None:
        try:
            import docker  # type: ignore[import-untyped]  # noqa: F401
        except ImportError as e:
            raise ImportError(
                "DockerRunner requires the [docker] extra. "
                "Install with: pip install 'skillspec-runners[docker]'"
            ) from e
        self._config = config or DockerRunnerConfig()

    async def __call__(
        self,
        skill: Skill,
        script: Script,
        arguments: dict[str, Any],
    ) -> Any:
        import docker

        script_path: Path | None = getattr(script, "path", None)
        if script_path is None:
            raise ScriptExecutionError(
                skill.frontmatter.name, script.name, "Script has no .path attribute"
            )

        ext = script_path.suffix.lower()
        images = {**_DEFAULT_IMAGES, **self._config.images}
        image = images.get(ext)
        if image is None:
            raise ValueError(f"No Docker image configured for extension {ext!r}")

        commands = {**_DEFAULT_COMMANDS}
        cmd = commands.get(ext, [ext])
        skill_dir = script_path.parent.parent
        rel_path = script_path.relative_to(skill_dir)

        stdin_bytes = json.dumps(arguments).encode()
        env = {"SKILLSPEC_SKILL_NAME": skill.frontmatter.name, "SKILLSPEC_SCRIPT_NAME": script.name}
        env.update(self._config.extra_env)

        client = docker.from_env()
        try:
            container = client.containers.create(
                image,
                command=[*cmd, f"/skill/{rel_path}"],
                volumes={str(skill_dir): {"bind": "/skill", "mode": "ro"}},
                working_dir="/skill",
                stdin_open=True,
                environment=env,
                network_mode=self._config.network_mode,
                read_only=self._config.read_only,
                mem_limit=self._config.memory_limit,
                user=str(self._config.run_as_uid),
            )
            try:
                sock = container.attach_socket(params={"stdin": 1, "stream": 1})
                sock._sock.sendall(stdin_bytes)
                sock._sock.close()
                container.start()
                container.wait(timeout=int(self._config.timeout_seconds))
                logs = container.logs(stdout=True, stderr=False)
                stdout = (
                    logs.decode(errors="replace").strip() if isinstance(logs, bytes) else str(logs)
                )
                exit_code = container.attrs.get("State", {}).get("ExitCode", 0)
                if exit_code != 0:
                    err = container.logs(stdout=False, stderr=True).decode(errors="replace").strip()
                    raise ScriptExecutionError(skill.frontmatter.name, script.name, err)
            finally:
                container.remove(force=True)
        finally:
            client.close()

        try:
            return json.loads(stdout)
        except json.JSONDecodeError:
            return stdout
