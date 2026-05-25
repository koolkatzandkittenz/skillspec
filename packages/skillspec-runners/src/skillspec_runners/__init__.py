"""skillspec-runners — pluggable script execution sandboxes.

Each runner implements the ScriptRunner protocol from skillspec.protocols
and can be supplied to FileSkillsSource (or any other source that produces
file-based scripts).

Built-in runners:
  - SubprocessRunner   local subprocess with timeout and env scrubbing
  - PythonRunner       in-process callable invocation (for InlineScript)
  - DockerRunner       fresh container per invocation (optional, [docker])
  - ModalRunner        Modal function invocation (optional, [modal])
  - WasmRunner         WASI sandbox (optional, [wasm])

PythonRunner is the only runner with no security boundary — it's intended
for InlineScript, where the script is a trusted in-process callable.

The optional runners are imported lazily; ImportError is raised only when
the class is instantiated, not at module import time.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from skillspec_runners.python_runner import PythonRunner
from skillspec_runners.subprocess_runner import (
    SubprocessRunner,
    SubprocessRunnerConfig,
    SubprocessTimeoutError,
)

if TYPE_CHECKING:
    # Type-checkers see these unconditionally; runtime imports are lazy.
    from skillspec_runners.docker_runner import DockerRunner, DockerRunnerConfig
    from skillspec_runners.modal_runner import ModalRunner, ModalRunnerConfig
    from skillspec_runners.wasm_runner import WasmRunner, WasmRunnerConfig


def __getattr__(name: str) -> object:
    """Lazy attribute access for optional runners.

    Importing skillspec_runners.DockerRunner triggers a runtime import of
    docker_runner; an ImportError there is re-raised with a helpful hint
    pointing at the [docker] extra.
    """
    optional = {
        "DockerRunner": ("docker_runner", "docker"),
        "DockerRunnerConfig": ("docker_runner", "docker"),
        "ModalRunner": ("modal_runner", "modal"),
        "ModalRunnerConfig": ("modal_runner", "modal"),
        "WasmRunner": ("wasm_runner", "wasm"),
        "WasmRunnerConfig": ("wasm_runner", "wasm"),
    }
    if name in optional:
        module_name, extra = optional[name]
        try:
            import importlib

            module = importlib.import_module(f"skillspec_runners.{module_name}")
            return getattr(module, name)
        except ImportError as e:
            raise ImportError(
                f"{name} requires the [{extra}] extra. "
                f"Install with: pip install 'skillspec-runners[{extra}]'"
            ) from e
    raise AttributeError(f"module 'skillspec_runners' has no attribute {name!r}")


__version__ = "0.0.1"

__all__ = [
    "DockerRunner",
    "DockerRunnerConfig",
    "ModalRunner",
    "ModalRunnerConfig",
    "PythonRunner",
    "SubprocessRunner",
    "SubprocessRunnerConfig",
    "SubprocessTimeoutError",
    "WasmRunner",
    "WasmRunnerConfig",
    "__version__",
]
