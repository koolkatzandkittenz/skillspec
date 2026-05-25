# Contributing

## Setup

This repo is a [uv workspace](https://docs.astral.sh/uv/concepts/projects/workspaces/).
All packages share a single virtual environment.

```bash
git clone <repo>
cd skillspec
uv sync --all-packages   # install all packages + dev deps into .venv
uv run prek install      # wire up pre-commit hooks
```

## Working on a single package

Each package under `packages/` is an independent uv project. You can scope
most operations to one package without touching the others.

**Run only that package's tests:**

```bash
uv run pytest packages/skillspec-core/tests
uv run pytest packages/skillspec-runners/tests
```

**Add a dependency to one package** (does not affect siblings):

```bash
uv add --package skillspec-core httpx
uv add --dev --package skillspec-runners pytest-docker
```

**Check types or lint for one package only:**

```bash
uv run mypy packages/skillspec-core/src
uv run ruff check packages/skillspec-core
```

Because packages share `.venv`, you never need to reinstall after editing
source — changes are visible immediately across the workspace.

## Pre-commit hooks

[prek](https://github.com/j178/prek) runs `ruff check --fix`, `ruff format`,
and `mypy packages` on every `git commit`. The config lives in
[`prek.toml`](prek.toml) at the workspace root.

**Run all hooks manually** (against staged files):

```bash
uv run prek run
```

**Run hooks against a single package** without staging anything:

```bash
uv run prek run --directory packages/skillspec-core
uv run prek run --directory packages/skillspec-runners
```

**Per-package hook config:** if a package needs different hook behaviour — a
tighter mypy baseline, extra lint rules, or a package-specific check — drop a
`prek.toml` inside that package directory and run it directly:

```bash
uv run prek run --cd packages/skillspec-serve-mcp
```

prek will pick up the local `prek.toml` and run only those hooks, fully
isolated from the workspace-root config. This lets package owners tighten or
extend the hook set without affecting other packages.

**Skip a hook for one commit** (use sparingly):

```bash
uv run prek run --skip mypy
PREK_SKIP=mypy git commit -m "wip"
```

## Quality bar

Every PR must pass:

```bash
uv run pytest -m "not docker and not modal"   # tests (no daemon required)
uv run mypy packages                           # zero mypy errors
uv run ruff check                              # zero lint errors
uv run ruff format --check                     # no formatting drift
```

The pre-commit hooks enforce ruff and mypy automatically. Run the full pytest
suite locally before opening a PR.

## Package map

| Package                         | What lives there                             |
| ------------------------------- | -------------------------------------------- |
| `skillspec-core`                | Models, sources, provider, builder           |
| `skillspec-runners`             | `SubprocessRunner`, `PythonRunner`, optional sandboxes |
| `skillspec-serve-mcp`           | FastMCP server bridge                        |
| `skillspec-serve-anthropic`     | Anthropic Messages adapter                   |
| `skillspec-serve-openai`        | OpenAI Responses adapter                     |
| `skillspec-cli`                 | Typer CLI                                    |
| `tests/conformance/`            | Cross-package end-to-end conformance suite   |

Changes to `skillspec-core` models or protocols are load-bearing for every
other package — run the full conformance suite (`uv run pytest -m conformance`)
when touching those.
