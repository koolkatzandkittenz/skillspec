"""Tests for SubprocessRunner.

Each test writes a tiny script to disk, constructs a real FileSkillsSource
over it, and runs the script via the runner. This is integration-level —
no mocking of subprocess execution.
"""

from __future__ import annotations

from pathlib import Path
from textwrap import dedent

import pytest
from skillspec.errors import ScriptExecutionError
from skillspec.sources.file import FileSkillsSource
from skillspec_runners import (
    SubprocessRunner,
    SubprocessRunnerConfig,
    SubprocessTimeoutError,
)


def _make_skill_with_script(
    root: Path,
    name: str,
    script_filename: str,
    script_body: str,
) -> Path:
    skill_dir = root / name
    skill_dir.mkdir()
    (skill_dir / "SKILL.md").write_text(f"---\nname: {name}\ndescription: test skill\n---\nbody")
    (skill_dir / "scripts").mkdir()
    (skill_dir / "scripts" / script_filename).write_text(script_body)
    return skill_dir


class TestPython:
    async def test_runs_python_script_and_returns_json(self, tmp_path: Path) -> None:
        _make_skill_with_script(
            tmp_path,
            "echo",
            "echo.py",
            dedent(
                """\
                import json, sys
                args = json.loads(sys.stdin.read())
                print(json.dumps({"got": args}))
                """
            ),
        )
        source = FileSkillsSource([tmp_path], script_runner=SubprocessRunner())
        skill = (await source.list_skills())[0]
        result = await skill.scripts[0].run(skill, {"x": 1, "y": "two"})
        assert result == {"got": {"x": 1, "y": "two"}}

    async def test_non_json_stdout_returned_as_string(self, tmp_path: Path) -> None:
        _make_skill_with_script(
            tmp_path,
            "plain",
            "plain.py",
            "print('hello world')",
        )
        source = FileSkillsSource([tmp_path], script_runner=SubprocessRunner())
        skill = (await source.list_skills())[0]
        result = await skill.scripts[0].run(skill, {})
        assert isinstance(result, str)
        assert "hello world" in result

    async def test_non_zero_exit_raises(self, tmp_path: Path) -> None:
        _make_skill_with_script(
            tmp_path,
            "bad",
            "bad.py",
            "import sys; sys.stderr.write('oops\\n'); sys.exit(2)",
        )
        source = FileSkillsSource([tmp_path], script_runner=SubprocessRunner())
        skill = (await source.list_skills())[0]
        with pytest.raises(ScriptExecutionError) as exc_info:
            await skill.scripts[0].run(skill, {})
        assert "oops" in str(exc_info.value)


class TestTimeout:
    async def test_timeout_kills_process(self, tmp_path: Path) -> None:
        _make_skill_with_script(
            tmp_path,
            "slow",
            "slow.py",
            "import time; time.sleep(10); print('done')",
        )
        config = SubprocessRunnerConfig(timeout_seconds=0.5)
        source = FileSkillsSource([tmp_path], script_runner=SubprocessRunner(config))
        skill = (await source.list_skills())[0]
        with pytest.raises(SubprocessTimeoutError):
            await skill.scripts[0].run(skill, {})


class TestEnvironment:
    async def test_env_is_scrubbed_by_default(
        self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
    ) -> None:
        monkeypatch.setenv("SECRET_VALUE", "should-not-leak")
        _make_skill_with_script(
            tmp_path,
            "leak",
            "leak.py",
            dedent(
                """\
                import os, json
                print(json.dumps({"leaked": os.environ.get("SECRET_VALUE", "absent")}))
                """
            ),
        )
        source = FileSkillsSource([tmp_path], script_runner=SubprocessRunner())
        skill = (await source.list_skills())[0]
        result = await skill.scripts[0].run(skill, {})
        assert result == {"leaked": "absent"}

    async def test_extra_env_passed_through(self, tmp_path: Path) -> None:
        _make_skill_with_script(
            tmp_path,
            "envtest",
            "envtest.py",
            dedent(
                """\
                import os, json
                print(json.dumps({"value": os.environ.get("MY_VAR", "absent")}))
                """
            ),
        )
        config = SubprocessRunnerConfig(extra_env={"MY_VAR": "hello"})
        source = FileSkillsSource([tmp_path], script_runner=SubprocessRunner(config))
        skill = (await source.list_skills())[0]
        result = await skill.scripts[0].run(skill, {})
        assert result == {"value": "hello"}

    async def test_skill_name_in_env(self, tmp_path: Path) -> None:
        _make_skill_with_script(
            tmp_path,
            "named",
            "named.py",
            dedent(
                """\
                import os, json
                print(json.dumps({
                    "skill": os.environ.get("SKILLSPEC_SKILL_NAME"),
                    "script": os.environ.get("SKILLSPEC_SCRIPT_NAME"),
                }))
                """
            ),
        )
        source = FileSkillsSource([tmp_path], script_runner=SubprocessRunner())
        skill = (await source.list_skills())[0]
        result = await skill.scripts[0].run(skill, {})
        assert result == {"skill": "named", "script": "named"}


class TestWorkingDirectory:
    async def test_cwd_is_skill_directory(self, tmp_path: Path) -> None:
        skill_dir = _make_skill_with_script(
            tmp_path,
            "cwdtest",
            "cwd.py",
            "import os; print(os.getcwd())",
        )
        source = FileSkillsSource([tmp_path], script_runner=SubprocessRunner())
        skill = (await source.list_skills())[0]
        result = await skill.scripts[0].run(skill, {})
        assert str(skill_dir) in result


class TestUnknownExtension:
    async def test_unknown_extension_raises(self, tmp_path: Path) -> None:
        skill_dir = tmp_path / "weird"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_text("---\nname: weird\ndescription: x\n---\nbody")
        (skill_dir / "scripts").mkdir()
        (skill_dir / "scripts" / "thing.rb").write_text("puts 'hi'")
        source = FileSkillsSource(
            [tmp_path],
            script_runner=SubprocessRunner(),
            allowed_script_extensions={".py", ".sh", ".rb"},
        )
        skill = (await source.list_skills())[0]
        with pytest.raises((ValueError, ScriptExecutionError)):
            await skill.scripts[0].run(skill, {})
