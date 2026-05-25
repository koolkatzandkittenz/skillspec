"""Tests for WasmRunner.

End-to-end tests require precompiled .wasm fixtures, which we don't ship.
The default suite verifies the API contract and that an appropriate error
is raised when no .wasm file accompanies a script.
"""

from __future__ import annotations

from pathlib import Path

import pytest

wasmtime = pytest.importorskip("wasmtime")

from skillspec.sources.file import FileSkillsSource  # noqa: E402
from skillspec_runners import WasmRunner, WasmRunnerConfig  # noqa: E402


class TestConfigDefaults:
    def test_defaults(self) -> None:
        cfg = WasmRunnerConfig()
        assert cfg.timeout_seconds > 0
        assert cfg.memory_pages_limit > 0

    def test_frozen(self) -> None:
        cfg = WasmRunnerConfig()
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            cfg.timeout_seconds = 999.0  # type: ignore[misc]


class TestMissingWasmFile:
    async def test_python_without_wasm_sibling_raises(self, tmp_path: Path) -> None:
        skill_dir = tmp_path / "noawasm"
        skill_dir.mkdir()
        (skill_dir / "SKILL.md").write_text("---\nname: noawasm\ndescription: test\n---\nbody")
        (skill_dir / "scripts").mkdir()
        (skill_dir / "scripts" / "thing.py").write_text("print('hi')")

        source = FileSkillsSource([tmp_path], script_runner=WasmRunner())
        skill = (await source.list_skills())[0]
        with pytest.raises((FileNotFoundError, ValueError)):
            await skill.scripts[0].run(skill, {})
