# skillspec

A framework-agnostic Python library for loading, composing, and serving
[Agent Skills](https://agentskills.io) to any agent.

Library packages install independently via `uv add <package-name>`; runners and serving surfaces are opt-in extras. Once published, the CLI is available as a global tool via `uv tool install skillspec-cli`.

## Quick start

```python
from skillspec.builder import SkillsProviderBuilder

provider = (
    SkillsProviderBuilder()
    .add_file_source("./skills")
    .build()
)

# Stage 1: discover
summaries = await provider.list_skills()

# Stage 2: load full instructions
skill = await provider.load_skill("pdf-extract")

# Stage 3: execute
result = await provider.run_script("pdf-extract", "extract", {"path": "doc.pdf"})
```

## Serve via MCP

```python
from skillspec_serve_mcp import build_mcp_server

server = build_mcp_server(provider)
server.run()
```

Or from the CLI:

```bash
skillspec serve mcp ./skills
```

## Composing sources

Sources stack via decorators — each wraps the one below it:

```python
from skillspec_runners import SubprocessRunner

provider = (
    SkillsProviderBuilder()
    .add_file_source("./skills", script_runner=SubprocessRunner())
    .add_inline_skills(my_generated_skill)
    .with_filter(lambda s: not s.frontmatter.name.startswith("internal-"))
    .with_cache(ttl_seconds=300)
    .with_approval(callback=cli_prompt)
    .with_audit(emitter=structlog_emitter)
    .build()
)
```

## Components

| Package                         | Description                              |
| ------------------------------- | ---------------------------------------- |
| `skillspec-core`                | Models, sources, provider, builder       |
| `skillspec-runners`             | Script execution sandboxes               |
| `skillspec-serve-mcp`           | FastMCP server                           |
| `skillspec-serve-anthropic`     | Anthropic Messages API adapter           |
| `skillspec-serve-openai`        | OpenAI Responses API adapter             |
| `skillspec-cli`                 | `skillspec` CLI                          |

## Layout

```
skillspec/
├── packages/
│   ├── skillspec-core/              Models, sources, provider, builder
│   ├── skillspec-runners/           Subprocess, Python, Docker, Modal, WASM runners
│   ├── skillspec-serve-mcp/         FastMCP server
│   ├── skillspec-serve-anthropic/   Anthropic Messages adapter
│   ├── skillspec-serve-openai/      OpenAI Responses adapter
│   └── skillspec-cli/               Typer CLI
├── docs/
│   └── spec.md                      Design document
└── tests/conformance/               Cross-package conformance suite
```

## Development

```bash
uv sync --all-packages
uv run pytest                        # full suite
uv run pytest -m conformance         # conformance suite only
uv run pytest -m "not docker"        # skip Docker-requiring tests
uv run mypy packages
uv run ruff check
uv run ruff format
```

Pre-commit hooks (ruff + mypy) run automatically on `git commit` via [prek](https://github.com/j178/prek).

## Further reading

- [Contributing](CONTRIBUTING.md) — workspace setup, per-package dev workflow, prek hooks
- [Design document](docs/spec.md) — motivation, architecture, design decisions
- [skillspec-core](packages/skillspec-core/README.md) — core package quickstart
- [skillspec-runners](packages/skillspec-runners/README.md) — runner reference
