# examples/

This directory contains the example skills and the Marimo notebooks that demonstrate them.

## Running the notebooks

Both notebooks use [uv inline script dependencies](https://docs.astral.sh/uv/guides/scripts/#declaring-script-dependencies) — no manual install needed. Run from the **repo root**:

```bash
# interactive (read-only, no cell editing)
uv run --with marimo marimo run examples/demo.py
uv run --with marimo marimo run examples/pixlpal_demo.py

# edit mode (full cell editing)
uv run --with marimo marimo edit examples/demo.py
uv run --with marimo marimo edit examples/pixlpal_demo.py
```

When prompted `Run in a sandboxed venv?` → answer **y**. uv resolves the local workspace packages via their relative paths.

---

## Notebooks

### `demo.py` — skillspec API and CLI tour

A read-only reference notebook that walks through every public surface of the skillspec library. No external services required — all cells run against in-memory or on-disk fixtures included in the repo.

| Section | What it covers |
|---|---|
| CLI Surface | `skillspec list`, `validate`, `show`, `run` via `typer.testing.CliRunner` |
| Core Models | `SkillFrontmatter`, `Skill`, `SkillSummary`, `TextContent`, `BlobContent`, `Approval` |
| Progressive Disclosure | Full `list → load → read_resource → run_script` funnel with an in-memory provider |
| Decorator Sources | `with_filter`, `with_deduplication`, `with_approval`, `with_audit`, `with_cache` — each with a live example |
| File Source | Discovery from `tests/conformance/fixtures/`, text vs binary resource reads |
| Anthropic Adapter | `build_tool_bundle`, `build_system_prompt_addendum`, `dispatch_tool_use` |
| OpenAI Adapter | `dispatch_function_call` in Responses API format |
| Error Hierarchy | All five exception types triggered live |
| Builder Cheat Sheet | Complete API reference in one code block |

### `pixlpal_demo.py` — interactive PixlPal skill explorer

An interactive notebook for working with the `pixlpal` skill against a live PixlPal server. Demonstrates the skillspec progressive-disclosure API in action — from discovery all the way to executing real HTTP API calls via bundled scripts.

**Requires** the PixlPal server running at `http://localhost:8000`:

```bash
# In the text2emoji repo:
uv run uvicorn app.server:app --reload
```

| Section | Skillspec stage | UI |
|---|---|---|
| Discovery | `list_skills()` | Auto-runs — shows skill table |
| Activation | `load_skill("pixlpal")` | Auto-runs — metadata + full SKILL.md rendered |
| Resources | `read_resource(name, resource)` | Dropdown picker → renders the selected reference |
| `health_check` | `run_script` | Button — pings `/health` |
| `create_pal` | `run_script` | Alias / traits / mode form → creates companion, auto-fills pal ID below |
| `chat` | `run_script` | Message textarea → response shown with color-coded callout by `response_mode` |
| `check_progress` | `run_script` | Button → token count + milestone table |
| `get_pal` | `run_script` | Button → full pal state as key/value table |

After creating a pal, its ID propagates automatically to the `chat`, `check_progress`, and `get_pal` cells via `mo.state` — no copy-pasting required.

---

## Skills

### `pixlpal/`

A spec-conformant skill for the [PixlPal API](https://github.com/zmacks/text2emoji), conforming to the [agentskills.io](https://agentskills.io) open standard.

```
pixlpal/
├── SKILL.md                    ← frontmatter (name, description, version, allowed-tools)
│                                 + content body (workflow, safety model, example session)
├── scripts/
│   ├── health_check.py         ← GET /health
│   ├── create_pal.py           ← POST /api/pixlpal
│   ├── chat.py                 ← POST /api/pixlpal/{id}/chat
│   ├── check_progress.py       ← GET /api/pixlpal/{id}/tokens/count
│   └── get_pal.py              ← GET /api/pixlpal/{id}
└── references/
    ├── api-guide.md            ← endpoint map, schemas, error codes, milestones
    └── personality-guide.md    ← trait recipes, mode comparison, design principles
```

All scripts read JSON arguments from stdin and write JSON to stdout. They use only stdlib (`urllib`, `json`, `sys`) — no extra dependencies beyond a running PixlPal server.

**Script argument reference:**

| Script | Required | Optional |
|---|---|---|
| `health_check` | — | `base_url` |
| `create_pal` | `alias` | `traits`, `personality_mode`, `base_url` |
| `chat` | `pixlpal_id`, `session_id`, `message` | `base_url` |
| `check_progress` | `pixlpal_id` | `base_url` |
| `get_pal` | `pixlpal_id` | `base_url` |

Use with any skillspec provider:

```python
from skillspec.builder import SkillsProviderBuilder
from skillspec_runners import SubprocessRunner

provider = (
    SkillsProviderBuilder()
    .add_file_source("examples/", script_runner=SubprocessRunner())
    .build()
)

summaries = await provider.list_skills()
skill     = await provider.load_skill("pixlpal")
guide     = await provider.read_resource("pixlpal", "api-guide")
result    = await provider.run_script("pixlpal", "create_pal", {"alias": "Zara"})
```
