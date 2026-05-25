"""Tests for DockerRunner.

These tests verify the runner's API contract without requiring a Docker
daemon. End-to-end tests (which DO require a daemon) are marked
`@pytest.mark.docker` and skipped by default.

To run the end-to-end tests:
    uv run pytest -m docker
"""

from __future__ import annotations

from pathlib import Path
from textwrap import dedent

import pytest

docker = pytest.importorskip("docker")

from skillspec_runners import DockerRunner, DockerRunnerConfig  # noqa: E402


class TestConfigDefaults:
    def test_secure_defaults(self) -> None:
        cfg = DockerRunnerConfig()
        assert cfg.network_mode == "none"
        assert cfg.read_only is True
        assert cfg.drop_all_capabilities is True
        assert cfg.run_as_uid != 0

    def test_frozen(self) -> None:
        cfg = DockerRunnerConfig()
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            cfg.network_mode = "bridge"  # type: ignore[misc]

    def test_image_override(self) -> None:
        cfg = DockerRunnerConfig(images={".py": "python:3.11-alpine"})
        assert cfg.images[".py"] == "python:3.11-alpine"


class TestConstruction:
    def test_default_config(self) -> None:
        runner = DockerRunner()
        assert runner is not None


def _docker_available() -> bool:
    try:
        client = docker.from_env()
        client.ping()
        return True
    except Exception:
        return False


@pytest.mark.docker
@pytest.mark.skipif(not _docker_available(), reason="Docker daemon not available")
class TestEndToEnd:
    async def test_python_script_runs(self, tmp_path: Path) -> None:
        from skillspec.sources.file import FileSkillsSource

        skill_dir = tmp_path / "echo"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_text("---\nname: echo\ndescription: test\n---\nbody")
        (skill_dir / "scripts").mkdir()
        (skill_dir / "scripts" / "echo.py").write_text(
            dedent(
                """\
                import json, sys
                args = json.loads(sys.stdin.read())
                print(json.dumps({"got": args}))
                """
            )
        )
        source = FileSkillsSource([tmp_path], script_runner=DockerRunner())
        skill = (await source.list_skills())[0]
        result = await skill.scripts[0].run(skill, {"x": 1})
        assert result == {"got": {"x": 1}}
