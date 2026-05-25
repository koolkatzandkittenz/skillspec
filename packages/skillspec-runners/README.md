# skillspec-runners

Script execution sandboxes for skillspec. Each runner implements the
`ScriptRunner` protocol and is passed to `FileSkillsSource` at construction time.

## Install

```bash
pip install skillspec-runners                  # subprocess + Python runners
pip install "skillspec-runners[docker]"        # adds DockerRunner
pip install "skillspec-runners[modal]"         # adds ModalRunner
pip install "skillspec-runners[wasm]"          # adds WasmRunner
```

## Runners

| Runner             | Isolation             | Use case                              |
| ------------------ | --------------------- | ------------------------------------- |
| `PythonRunner`     | None (in-process)     | Trusted `InlineScript` callables      |
| `SubprocessRunner` | OS process            | Local scripts, untrusted code paths   |
| `DockerRunner`     | Container per run     | Strong isolation, requires Docker     |
| `ModalRunner`      | Cloud sandbox         | Heavy compute, ephemeral runs         |
| `WasmRunner`       | WASI sandbox          | Fastest fully-sandboxed option        |

## Usage

```python
from skillspec.builder import SkillsProviderBuilder
from skillspec_runners import SubprocessRunner, SubprocessRunnerConfig

runner = SubprocessRunner(
    SubprocessRunnerConfig(
        timeout_seconds=10.0,
        extra_env={"API_KEY": "..."},
    )
)

provider = (
    SkillsProviderBuilder()
    .add_file_source("./skills", script_runner=runner)
    .build()
)
```

## How runners work

When `provider.run_script(skill, script_name, arguments)` is called on a
`FileSkillsSource`, the runner receives:

- `skill` — the `Skill` model
- `script` — the `Script` object (with a `.path` attribute for file scripts)
- `arguments` — a `dict` of named arguments

The runner serializes `arguments` to JSON, passes them on stdin, and returns
the parsed JSON stdout (or raw string if stdout is not valid JSON).

## Implementing a custom runner

```python
from typing import Any
from skillspec.models import Skill
from skillspec.protocols import Script

class MyRunner:
    async def __call__(
        self,
        skill: Skill,
        script: Script,
        arguments: dict[str, Any],
    ) -> Any:
        ...
```

Any callable matching this signature is a valid `ScriptRunner`.
