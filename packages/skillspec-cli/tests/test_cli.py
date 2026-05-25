"""Tests for the skillspec CLI.

Use typer.testing.CliRunner to invoke commands in-process. Each test
sets up a real on-disk skill in tmp_path and exercises the CLI against it.
"""

from __future__ import annotations

import json
from pathlib import Path
from textwrap import dedent

import pytest
from skillspec_cli import app
from typer.testing import CliRunner


@pytest.fixture
def runner() -> CliRunner:
    return CliRunner()


@pytest.fixture
def skills_dir(tmp_path: Path) -> Path:
    root = tmp_path / "skills"
    root.mkdir()
    s = root / "greet"
    s.mkdir()
    (s / "SKILL.md").write_text(
        dedent(
            """\
            ---
            name: greet
            description: Greets the user.
            version: 1.0.0
            ---

            # Greeting
            Say hi.
            """
        )
    )
    return root


@pytest.fixture
def skills_dir_with_script(tmp_path: Path) -> Path:
    root = tmp_path / "skills"
    root.mkdir()
    s = root / "math"
    s.mkdir()
    (s / "SKILL.md").write_text("---\nname: math\ndescription: math stuff\n---\nbody")
    (s / "scripts").mkdir()
    (s / "scripts" / "add.py").write_text(
        dedent(
            """\
            import json, sys
            args = json.loads(sys.stdin.read())
            print(json.dumps({"sum": args["a"] + args["b"]}))
            """
        )
    )
    return root


class TestList:
    def test_lists_a_skill(self, runner: CliRunner, skills_dir: Path) -> None:
        result = runner.invoke(app, ["list", str(skills_dir)])
        assert result.exit_code == 0
        assert "greet" in result.stdout
        assert "Greets the user" in result.stdout

    def test_empty_dir_nonzero(self, runner: CliRunner, tmp_path: Path) -> None:
        empty = tmp_path / "empty"
        empty.mkdir()
        result = runner.invoke(app, ["list", str(empty)])
        assert result.exit_code != 0

    def test_nonexistent_path_fails(self, runner: CliRunner, tmp_path: Path) -> None:
        result = runner.invoke(app, ["list", str(tmp_path / "nope")])
        assert result.exit_code != 0


class TestValidate:
    def test_valid_dir_zero(self, runner: CliRunner, skills_dir: Path) -> None:
        result = runner.invoke(app, ["validate", str(skills_dir)])
        assert result.exit_code == 0

    def test_invalid_dir_nonzero(self, runner: CliRunner, tmp_path: Path) -> None:
        root = tmp_path / "skills"
        root.mkdir()
        s = root / "broken"
        s.mkdir()
        (s / "SKILL.md").write_text("not valid frontmatter")
        result = runner.invoke(app, ["validate", str(root)])
        assert result.exit_code != 0


class TestShow:
    def test_shows_known_skill(self, runner: CliRunner, skills_dir: Path) -> None:
        result = runner.invoke(app, ["show", str(skills_dir), "greet"])
        assert result.exit_code == 0
        assert "Greeting" in result.stdout

    def test_unknown_skill_nonzero(self, runner: CliRunner, skills_dir: Path) -> None:
        result = runner.invoke(app, ["show", str(skills_dir), "nope"])
        assert result.exit_code != 0


class TestRun:
    def test_run_with_json_args(self, runner: CliRunner, skills_dir_with_script: Path) -> None:
        result = runner.invoke(
            app,
            [
                "run",
                str(skills_dir_with_script),
                "math",
                "add",
                "--json",
                '{"a": 2, "b": 3}',
            ],
        )
        assert result.exit_code == 0
        data = json.loads(result.stdout.strip().splitlines()[-1])
        assert data == {"sum": 5}

    def test_run_with_arg_pairs(self, runner: CliRunner, skills_dir_with_script: Path) -> None:
        result = runner.invoke(
            app,
            [
                "run",
                str(skills_dir_with_script),
                "math",
                "add",
                "--arg",
                "a=10",
                "--arg",
                "b=20",
            ],
        )
        assert result.exit_code == 0
        # KEY=VALUE pairs may be passed as strings; the script does
        # arithmetic on parsed values, so the CLI must parse them as JSON.
        data = json.loads(result.stdout.strip().splitlines()[-1])
        assert data == {"sum": 30}
