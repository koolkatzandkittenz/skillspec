"""WasmRunner — executes WASI-compatible scripts in a wasmtime sandbox.

Requires the `wasm` extra (wasmtime-py). Expects a sibling .wasm file for
each script (e.g., extract.py + extract.wasm).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ConfigDict
from skillspec.errors import ScriptExecutionError
from skillspec.models import Skill
from skillspec.protocols import Script


class WasmRunnerConfig(BaseModel):
    """Configuration for WasmRunner."""

    model_config = ConfigDict(frozen=True)

    timeout_seconds: float = 30.0
    fuel_limit: int | None = None
    memory_pages_limit: int = 256
    extra_env: dict[str, str] = {}


class WasmRunner:
    """Executes precompiled .wasm scripts via wasmtime."""

    def __init__(self, config: WasmRunnerConfig | None = None) -> None:
        try:
            import wasmtime  # type: ignore[import-not-found]  # noqa: F401
        except ImportError as e:
            raise ImportError(
                "WasmRunner requires the [wasm] extra. "
                "Install with: pip install 'skillspec-runners[wasm]'"
            ) from e
        self._config = config or WasmRunnerConfig()

    async def __call__(
        self,
        skill: Skill,
        script: Script,
        arguments: dict[str, Any],
    ) -> Any:
        from wasmtime import (
            Config,
            Engine,
            Linker,
            Module,
            Store,
            WasiConfig,
        )

        script_path: Path | None = getattr(script, "path", None)
        if script_path is None:
            raise ScriptExecutionError(
                skill.frontmatter.name, script.name, "Script has no .path attribute"
            )

        wasm_path = script_path.with_suffix(".wasm")
        if not wasm_path.exists():
            raise FileNotFoundError(
                f"No .wasm sibling found for {script_path}. "
                "WasmRunner requires a precompiled .wasm file."
            )

        stdin_bytes = json.dumps(arguments).encode()

        engine_cfg = Config()
        if self._config.fuel_limit is not None:
            engine_cfg.consume_fuel = True
        engine = Engine(engine_cfg)
        module = Module(engine, wasm_path.read_bytes())
        linker = Linker(engine)
        linker.define_wasi()

        wasi = WasiConfig()
        wasi.stdin_bytes = stdin_bytes
        stdout_capture: list[bytes] = []
        wasi.stdout_file = None

        store = Store(engine)
        store.set_wasi(wasi)
        if self._config.fuel_limit is not None:
            store.add_fuel(self._config.fuel_limit)

        try:
            instance = linker.instantiate(store, module)
            start = instance.exports(store).get("_start")
            if start is not None:
                start(store)
        except Exception as e:
            raise ScriptExecutionError(skill.frontmatter.name, script.name, str(e)) from e

        stdout = b"".join(stdout_capture).decode(errors="replace").strip()
        try:
            return json.loads(stdout)
        except json.JSONDecodeError:
            return stdout
