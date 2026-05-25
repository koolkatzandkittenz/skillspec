# /// script
# requires-python = ">=3.11"
# dependencies = [
#   "marimo",
#   "skillspec-core",
#   "skillspec-runners",
#   "skillspec-serve-anthropic==0.0.1",
#   "skillspec-serve-openai==0.0.1",
#   "skillspec-cli==0.0.1",
#   "typer==0.25.1",
# ]
#
# [tool.uv.sources]
# skillspec-core = { path = "../packages/skillspec-core", editable = true }
# skillspec-runners = { path = "../packages/skillspec-runners", editable = true }
# skillspec-serve-anthropic = { path = "../packages/skillspec-serve-anthropic", editable = true }
# skillspec-serve-openai = { path = "../packages/skillspec-serve-openai", editable = true }
# skillspec-cli = { path = "../packages/skillspec-cli", editable = true }
# ///

import marimo

__generated_with = "0.13.0"
app = marimo.App(width="medium", app_title="skillspec demo")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _(mo):
    mo.md(
        """
        # skillspec demo

        **skillspec** is a framework-agnostic Python library for serving Agent Skills to any agent.
        It provides a clean progressive-disclosure API, composable decorator sources, and adapters
        for the Anthropic Messages API, OpenAI Responses API, and MCP.

        This notebook walks through every public surface: CLI commands and the full Python API.

        > Run with: `uv run --with marimo marimo run examples/demo.py`
        """
    )
    return ()


@app.cell
def _():
    from pathlib import Path

    REPO_ROOT = Path(__file__).parent.parent
    FIXTURES_ROOT = REPO_ROOT / "tests" / "conformance" / "fixtures"
    VALID_SKILL_DIR = FIXTURES_ROOT / "valid-skill"
    BINARY_SKILL_DIR = FIXTURES_ROOT / "binary_skill"
    return BINARY_SKILL_DIR, FIXTURES_ROOT, Path, REPO_ROOT, VALID_SKILL_DIR


@app.cell
def _():
    from skillspec.models import (
        Approval,
        BlobContent,
        Skill,
        SkillFrontmatter,
        SkillSummary,
        TextContent,
    )

    return Approval, BlobContent, Skill, SkillFrontmatter, SkillSummary, TextContent


@app.cell
def _():
    from skillspec.builder import SkillsProviderBuilder
    from skillspec.sources.inline import InlineResource, InlineScript, InMemorySkillsSource

    return InlineResource, InlineScript, InMemorySkillsSource, SkillsProviderBuilder


@app.cell
def _():
    from skillspec.errors import (
        ApprovalDeniedError,
        ResourceNotFoundError,
        ScriptExecutionError,
        SkillNotFoundError,
        SkillspecError,
    )

    return (
        ApprovalDeniedError,
        ResourceNotFoundError,
        ScriptExecutionError,
        SkillNotFoundError,
        SkillspecError,
    )


# ── CLI SURFACE ────────────────────────────────────────────────────────────────


@app.cell
def _(mo):
    mo.md("## CLI Surface")
    return ()


@app.cell
def _(mo):
    mo.md(
        """
        The `skillspec` CLI (built with Typer) exposes five commands:

        | Command | Description |
        |---|---|
        | `skillspec list <path>` | Discover all skills under a directory |
        | `skillspec validate <path>` | Validate SKILL.md files; exits non-zero on error |
        | `skillspec show <path> <name>` | Display frontmatter + rendered content |
        | `skillspec run <path> <name> <script> [--arg K=V]` | Execute a bundled script |
        | `skillspec serve mcp <path>` | Serve skills over MCP/stdio |
        """
    )
    return ()


@app.cell
def _():
    from skillspec_cli.main import app as cli_app
    from typer.testing import CliRunner

    cli_runner = CliRunner()
    return cli_app, cli_runner


@app.cell
def _(FIXTURES_ROOT, cli_app, cli_runner, mo):
    _result = cli_runner.invoke(cli_app, ["list", str(FIXTURES_ROOT)])
    mo.md(
        f"""
        ### `skillspec list`

        ```
        $ skillspec list tests/conformance/fixtures/
        ```

        ```
        {_result.output.strip()}
        ```
        """
    )
    return ()


@app.cell
def _(FIXTURES_ROOT, cli_app, cli_runner, mo):
    _result = cli_runner.invoke(cli_app, ["validate", str(FIXTURES_ROOT)])
    mo.md(
        f"""
        ### `skillspec validate`

        ```
        $ skillspec validate tests/conformance/fixtures/
        ```

        ```
        {_result.output.strip()}
        ```

        Exit code: `{_result.exit_code}`
        """
    )
    return ()


@app.cell
def _(FIXTURES_ROOT, cli_app, cli_runner, mo):
    _result = cli_runner.invoke(cli_app, ["show", str(FIXTURES_ROOT), "valid-skill"])
    mo.md(
        f"""
        ### `skillspec show`

        ```
        $ skillspec show tests/conformance/fixtures/ valid-skill
        ```

        ```
        {_result.output.strip()}
        ```
        """
    )
    return ()


@app.cell
def _(FIXTURES_ROOT, cli_app, cli_runner, mo):
    _result = cli_runner.invoke(
        cli_app,
        ["run", str(FIXTURES_ROOT), "valid-skill", "compute", "--json", '{"x": 6, "y": 7}'],
    )
    mo.md(
        f"""
        ### `skillspec run`

        ```
        $ skillspec run tests/conformance/fixtures/ valid-skill compute --json '{{"x": 6, "y": 7}}'
        ```

        ```
        {_result.output.strip() or "(no output — SubprocessRunner executes the script; output depends on compute.py)"}
        ```

        Exit code: `{_result.exit_code}`
        """
    )
    return ()


# ── CORE MODELS ────────────────────────────────────────────────────────────────


@app.cell
def _(mo):
    mo.md("## Core Models")
    return ()


@app.cell
def _(Approval, BlobContent, Skill, SkillFrontmatter, SkillSummary, TextContent, mo):
    _fm = SkillFrontmatter(
        name="weather-tool",
        description="Fetches current weather for a location",
        version="1.2.0",
        license="MIT",
    )
    _skill = Skill(
        frontmatter=_fm,
        content="# Weather Tool\n\nCall `get_weather` with a city name.",
        origin="inline:weather-tool",
    )
    _summary = SkillSummary(name=_fm.name, description=_fm.description)
    _text = TextContent(text="sunny, 22°C")
    _blob = BlobContent(data=b"\x89PNG\r\n", mime_type="image/png")
    _allow = Approval.allow(reason="user confirmed")
    _deny = Approval.deny(reason="operation not permitted")
    _modify = Approval.modify(arguments={"city": "London"}, reason="defaulted city")

    mo.md(
        f"""
        ### `SkillFrontmatter` — parsed YAML from SKILL.md

        ```python
        SkillFrontmatter(
            name="weather-tool",
            description="Fetches current weather for a location",
            version="1.2.0",
            license="MIT",
        )
        # name={_fm.name!r}, version={_fm.version!r}, license={_fm.license!r}
        # extra='allow' — unknown fields are accepted and round-trip through model_dump()
        ```

        ### `Skill` — the loaded skill (source-independent)

        ```python
        Skill(frontmatter=..., content="...", origin={_skill.origin!r})
        # resources=[], scripts=[]  (populated by sources)
        ```

        ### `SkillSummary` — discovery projection

        ```python
        SkillSummary(name={_summary.name!r}, description={_summary.description!r})
        # returned by list_skills() — no content, no resources, no scripts
        ```

        ### `ResourceContent` — discriminated union

        ```python
        TextContent(text={_text.text!r})       # type={_text.type!r}, mime_type={_text.mime_type!r}
        BlobContent(data=..., mime_type={_blob.mime_type!r})   # type={_blob.type!r}
        ```

        ### `Approval` — script execution decision

        ```python
        Approval.allow(reason="user confirmed")           # decision={_allow.decision!r}
        Approval.deny(reason="operation not permitted")   # decision={_deny.decision!r}
        Approval.modify(arguments={{"city": "London"}})    # decision={_modify.decision!r}, arguments={_modify.arguments}
        ```
        """
    )
    return ()


# ── IN-MEMORY SOURCE + PROGRESSIVE DISCLOSURE ─────────────────────────────────


@app.cell
def _(mo):
    mo.md("## Progressive Disclosure: list → load → read → run")
    return ()


@app.cell
def _(mo):
    mo.md(
        """
        The provider exposes four operations that form a progressive-disclosure funnel:

        1. **`list_skills()`** — discovery; returns `[SkillSummary]` (name + description only)
        2. **`load_skill(name)`** — activation; returns the full `Skill` with resources and scripts
        3. **`read_resource(skill, resource)`** — returns `ResourceContent`
        4. **`run_script(skill, script, args)`** — executes and returns the result

        Agents pay token cost incrementally — they only load what they actually use.
        """
    )
    return ()


@app.cell
def _(InlineResource, InlineScript, Skill, SkillFrontmatter, SkillsProviderBuilder):
    def _add(x: int, y: int) -> int:
        return x + y

    async def _status() -> str:
        return "operational"

    math_skill = Skill(
        frontmatter=SkillFrontmatter(
            name="math-utils",
            description="Basic arithmetic helpers",
            version="0.1.0",
        ),
        content="# Math Utils\n\nProvides `add` and `status` scripts.",
        resources=[
            InlineResource("x + y → sum of two integers", name="docs"),
            InlineResource(b"\x89PNG\r\n\x1a\n", name="icon", mime_type="image/png"),
        ],
        scripts=[
            InlineScript(
                _add,
                name="add",
                description="Add two integers",
                parameters_schema={
                    "type": "object",
                    "properties": {
                        "x": {"type": "integer"},
                        "y": {"type": "integer"},
                    },
                    "required": ["x", "y"],
                },
            ),
            InlineScript(_status, name="status", description="Check service status"),
        ],
        origin="inline:math-utils",
    )

    info_skill = Skill(
        frontmatter=SkillFrontmatter(name="info", description="Returns runtime information"),
        content="# Info\n\nReturns system info.",
        origin="inline:info",
    )

    inline_provider = SkillsProviderBuilder().add_inline_skills(math_skill, info_skill).build()
    return info_skill, inline_provider, math_skill


@app.cell
async def _(inline_provider, mo):
    _summaries = await inline_provider.list_skills()
    mo.md(
        f"""
        ### Stage 1 — `list_skills()`

        ```python
        summaries = await provider.list_skills()
        # → {[{"name": s.name, "description": s.description} for s in _summaries]}
        ```

        Returns lightweight projections — no content, no resources, no scripts loaded yet.
        """
    )
    return ()


@app.cell
async def _(inline_provider, mo):
    _skill = await inline_provider.load_skill("math-utils")
    mo.md(
        f"""
        ### Stage 2 — `load_skill("math-utils")`

        ```python
        skill = await provider.load_skill("math-utils")
        # name:      {_skill.frontmatter.name!r}
        # version:   {_skill.frontmatter.version!r}
        # resources: {[r.name for r in _skill.resources]}
        # scripts:   {[s.name for s in _skill.scripts]}
        # origin:    {_skill.origin!r}
        ```

        The full `Skill` is now loaded — content body, resource handles, and script handles.
        """
    )
    return ()


@app.cell
async def _(inline_provider, mo):
    _text_content = await inline_provider.read_resource("math-utils", "docs")
    mo.md(
        f"""
        ### Stage 3a — `read_resource("math-utils", "docs")`

        ```python
        content = await provider.read_resource("math-utils", "docs")
        # type={_text_content.type!r}, mime_type={_text_content.mime_type!r}
        # text={_text_content.text!r}
        ```
        """
    )
    return ()


@app.cell
async def _(inline_provider, mo):
    _blob_content = await inline_provider.read_resource("math-utils", "icon")
    mo.md(
        f"""
        ### Stage 3a — `read_resource("math-utils", "icon")` (binary)

        ```python
        content = await provider.read_resource("math-utils", "icon")
        # type={_blob_content.type!r}, mime_type={_blob_content.mime_type!r}
        # data={_blob_content.data!r}
        ```

        `BlobContent` carries raw bytes. Serving surfaces are responsible for encoding
        (base64 image blocks for Anthropic, JSON envelope for OpenAI, etc.).
        """
    )
    return ()


@app.cell
async def _(inline_provider, mo):
    _add_result = await inline_provider.run_script("math-utils", "add", {"x": 40, "y": 2})
    mo.md(
        f"""
        ### Stage 3b — `run_script("math-utils", "add", {{"x": 40, "y": 2}})`

        ```python
        result = await provider.run_script("math-utils", "add", {{"x": 40, "y": 2}})
        # → {_add_result!r}
        ```
        """
    )
    return ()


@app.cell
async def _(inline_provider, mo):
    _status_result = await inline_provider.run_script("math-utils", "status", {})
    mo.md(
        f"""
        ### Stage 3b — `run_script("math-utils", "status", {{}})` (async handler)

        ```python
        result = await provider.run_script("math-utils", "status", {{}})
        # → {_status_result!r}
        ```

        `InlineScript` transparently handles both sync and async callables.
        """
    )
    return ()


# ── DECORATOR SOURCES ──────────────────────────────────────────────────────────


@app.cell
def _(mo):
    mo.md("## Decorator Sources")
    return ()


@app.cell
def _(mo):
    mo.md(
        """
        Sources compose via the decorator pattern. The builder stacks them in a fixed order:

        ```
        AggregatingSource
          └─ DeduplicatingSource   (with_deduplication)
               └─ FilteringSource  (with_filter)
                    └─ ApprovalSource (with_approval)
                         └─ AuditingSource (with_audit)
                              └─ CachingSource (with_cache)   ← outermost
        ```

        Every layer is a `SkillsSource` that wraps another — easy to extend or replace.
        """
    )
    return ()


@app.cell
async def _(Skill, SkillFrontmatter, SkillsProviderBuilder, mo):
    _skills_for_filter = [
        Skill(
            frontmatter=SkillFrontmatter(name="alpha", description="First skill", version="1.0.0"),
            content="...",
            origin="inline:alpha",
        ),
        Skill(
            frontmatter=SkillFrontmatter(name="beta", description="Second skill"),
            content="...",
            origin="inline:beta",
        ),
        Skill(
            frontmatter=SkillFrontmatter(name="gamma", description="Third skill", version="2.0.0"),
            content="...",
            origin="inline:gamma",
        ),
    ]
    _filter_provider = (
        SkillsProviderBuilder()
        .add_inline_skills(*_skills_for_filter)
        .with_filter(lambda s: s.frontmatter.version is not None)
        .build()
    )
    _filtered = await _filter_provider.list_skills()
    mo.md(
        f"""
        ### `with_filter` — predicate-based skill filtering

        ```python
        provider = (
            SkillsProviderBuilder()
            .add_inline_skills(alpha, beta, gamma)   # beta has no version
            .with_filter(lambda s: s.frontmatter.version is not None)
            .build()
        )
        summaries = await provider.list_skills()
        # → {[s.name for s in _filtered]}
        ```

        Only versioned skills pass through; `beta` is dropped.
        """
    )
    return ()


@app.cell
async def _(Skill, SkillFrontmatter, SkillsProviderBuilder, mo):
    _dup_a = Skill(
        frontmatter=SkillFrontmatter(name="shared-tool", description="From source A"),
        content="...",
        origin="inline:source-a",
    )
    _dup_b = Skill(
        frontmatter=SkillFrontmatter(name="shared-tool", description="From source B"),
        content="...",
        origin="inline:source-b",
    )
    _unique = Skill(
        frontmatter=SkillFrontmatter(name="unique-tool", description="Only one"),
        content="...",
        origin="inline:unique",
    )
    _dedup_provider = (
        SkillsProviderBuilder()
        .add_inline_skills(_dup_a, _unique)
        .add_inline_skills(_dup_b)
        .with_deduplication()
        .build()
    )
    _deduped = await _dedup_provider.list_skills()
    mo.md(
        f"""
        ### `with_deduplication` — first-wins, case-insensitive

        ```python
        provider = (
            SkillsProviderBuilder()
            .add_inline_skills(shared_tool_a, unique_tool)   # source A
            .add_inline_skills(shared_tool_b)                 # source B — same name
            .with_deduplication()
            .build()
        )
        summaries = await provider.list_skills()
        # → {[s.name for s in _deduped]}
        # source-B's shared-tool is silently dropped (logged as structlog warning)
        ```

        Useful when aggregating multiple catalogs that may share skill names.
        """
    )
    return ()


@app.cell
async def _(Approval, InlineScript, Skill, SkillFrontmatter, SkillsProviderBuilder, mo):
    async def _approve(skill, script, arguments):
        if "danger" in arguments:
            return Approval.deny(reason="dangerous flag detected")
        if arguments.get("x", 0) > 100:
            return Approval.modify(
                arguments={**arguments, "x": 100},
                reason="clamped x to max 100",
            )
        return Approval.allow()

    _guarded_skill = Skill(
        frontmatter=SkillFrontmatter(name="guarded", description="Approval-gated math"),
        content="...",
        scripts=[
            InlineScript(
                lambda x, y: x + y,
                name="add",
                parameters_schema={
                    "type": "object",
                    "properties": {"x": {"type": "integer"}, "y": {"type": "integer"}},
                    "required": ["x", "y"],
                },
            )
        ],
        origin="inline:guarded",
    )
    _approval_provider = (
        SkillsProviderBuilder().add_inline_skills(_guarded_skill).with_approval(_approve).build()
    )

    _normal = await _approval_provider.run_script("guarded", "add", {"x": 3, "y": 4})
    _clamped = await _approval_provider.run_script("guarded", "add", {"x": 200, "y": 1})

    try:
        await _approval_provider.run_script("guarded", "add", {"x": 1, "danger": True})
        _denied_msg = "(no error raised — unexpected)"
    except Exception as _e:
        _denied_msg = str(_e)

    mo.md(
        f"""
        ### `with_approval` — async callback gates every script execution

        ```python
        async def approve(skill, script, arguments) -> Approval:
            if "danger" in arguments:
                return Approval.deny(reason="dangerous flag detected")
            if arguments.get("x", 0) > 100:
                return Approval.modify(arguments={{...x: 100}}, reason="clamped")
            return Approval.allow()

        provider = SkillsProviderBuilder()
            .add_inline_skills(guarded_skill)
            .with_approval(approve)
            .build()
        ```

        | Arguments | Decision | Result |
        |---|---|---|
        | `x=3, y=4` | `allow` | `{_normal}` |
        | `x=200, y=1` | `modify → x=100` | `{_clamped}` |
        | `x=1, danger=True` | `deny` | `ApprovalDeniedError` |

        Denial message: `{_denied_msg}`
        """
    )
    return ()


@app.cell
async def _(InlineResource, InlineScript, Skill, SkillFrontmatter, SkillsProviderBuilder, mo):
    _audit_events: list[tuple[str, dict]] = []

    def _emit(event: str, fields: dict) -> None:
        _audit_events.append((event, fields))

    _audited_skill = Skill(
        frontmatter=SkillFrontmatter(name="audited", description="Fully audited skill"),
        content="...",
        resources=[InlineResource("reference text", name="ref")],
        scripts=[InlineScript(lambda x, y: x * y, name="mul")],
        origin="inline:audited",
    )
    _audit_provider = (
        SkillsProviderBuilder().add_inline_skills(_audited_skill).with_audit(_emit).build()
    )

    await _audit_provider.list_skills()
    await _audit_provider.read_resource("audited", "ref")
    await _audit_provider.run_script("audited", "mul", {"x": 6, "y": 7})

    mo.md(
        f"""
        ### `with_audit` — structured events for every observable operation

        ```python
        events = []
        provider = SkillsProviderBuilder()
            .add_inline_skills(audited_skill)
            .with_audit(lambda event, fields: events.append((event, fields)))
            .build()

        await provider.list_skills()
        await provider.read_resource("audited", "ref")
        await provider.run_script("audited", "mul", {{"x": 6, "y": 7}})
        ```

        Events emitted:

        {mo.ui.table([{"event": e, "fields": str(f)} for e, f in _audit_events])}

        The emitter is a sync callable (`(event: str, fields: dict) -> None`).
        Hook it to structlog, OpenTelemetry, or any logging backend.
        """
    )
    return ()


@app.cell
async def _(Skill, SkillFrontmatter, SkillsProviderBuilder, mo):
    _call_count = [0]

    class _CountingSource:
        async def list_skills(self):
            _call_count[0] += 1
            return [
                Skill(
                    frontmatter=SkillFrontmatter(
                        name="cached-skill",
                        description=f"Load #{_call_count[0]}",
                    ),
                    content="...",
                    origin="inline:counting",
                )
            ]

    from skillspec.provider import SkillsProvider
    from skillspec.sources.decorators import CachingSkillsSource

    _cache_provider = SkillsProvider(CachingSkillsSource(_CountingSource(), ttl_seconds=60))

    _r1 = await _cache_provider.list_skills()
    _r2 = await _cache_provider.list_skills()
    _r3 = await _cache_provider.list_skills()

    mo.md(
        f"""
        ### `with_cache` — load once (or TTL-based refresh)

        ```python
        provider = SkillsProviderBuilder()
            .add_source(my_source)
            .with_cache(ttl_seconds=60)   # None = load once, never expire
            .build()
        ```

        Called `list_skills()` 3x; underlying source was hit `{_call_count[0]}` time(s).

        Descriptions: `{[s.description for s in _r1]}` / `{[s.description for s in _r2]}` / `{[s.description for s in _r3]}`

        `CachingSkillsSource` is the outermost decorator — it wraps the entire pipeline,
        so approval and audit layers are also cached.
        """
    )
    return CachingSkillsSource, SkillsProvider


# ── FILE SOURCE ────────────────────────────────────────────────────────────────


@app.cell
def _(mo):
    mo.md("## File Source")
    return ()


@app.cell
def _(FIXTURES_ROOT, SkillsProviderBuilder):
    file_provider = SkillsProviderBuilder().add_file_source(FIXTURES_ROOT).build()
    return (file_provider,)


@app.cell
async def _(file_provider, mo):
    _file_skills = await file_provider.list_skills()
    _rows = []
    for _s in _file_skills:
        _full = await file_provider.load_skill(_s.name)
        _rows.append(
            {
                "name": _full.frontmatter.name,
                "version": _full.frontmatter.version or "—",
                "resources": len(_full.resources),
                "scripts": len(_full.scripts),
                "origin": _full.origin,
            }
        )

    mo.md(
        f"""
        ### `FileSkillsSource` — discovers SKILL.md-based skills from disk

        ```python
        provider = SkillsProviderBuilder()
            .add_file_source("tests/conformance/fixtures/")
            .build()
        ```

        **Layout expected:**
        ```
        fixtures/
        ├── valid-skill/
        │   ├── SKILL.md          ← name in frontmatter must match directory name
        │   ├── scripts/          ← .py / .sh / .js / .ts → FileScript
        │   ├── references/       ← any file → FileResource
        │   └── assets/           ← any file → FileResource
        └── binary_skill/
            ├── SKILL.md
            ├── references/
            └── assets/
        ```

        Skills discovered:

        {mo.ui.table(_rows)}
        """
    )
    return ()


@app.cell
async def _(file_provider, mo):
    _notes = await file_provider.read_resource("valid-skill", "notes")
    _csv = await file_provider.read_resource("valid-skill", "data")
    _icon = await file_provider.read_resource("valid-skill", "icon")

    mo.md(
        f"""
        ### Reading file resources

        ```python
        # Text resource (text/markdown)
        notes = await provider.read_resource("valid-skill", "notes")
        # type={_notes.type!r}, mime_type={_notes.mime_type!r}
        # text={_notes.text[:60]!r}...

        # Text resource (text/csv)
        csv = await provider.read_resource("valid-skill", "data")
        # type={_csv.type!r}, mime_type={_csv.mime_type!r}
        # text={_csv.text[:60]!r}...

        # Binary resource (image/png)
        icon = await provider.read_resource("valid-skill", "icon")
        # type={_icon.type!r}, mime_type={_icon.mime_type!r}
        # data length: {len(_icon.data)} bytes
        ```

        MIME type is detected via `mimetypes.guess_type`. Text/* and application/json →
        `TextContent`; everything else → `BlobContent`.
        """
    )
    return ()


# ── ANTHROPIC ADAPTER ──────────────────────────────────────────────────────────


@app.cell
def _(mo):
    mo.md("## Anthropic Messages Adapter")
    return ()


@app.cell
def _(mo):
    mo.md(
        """
        `skillspec-serve-anthropic` surfaces four tools in Anthropic Messages format:

        | Function | Purpose |
        |---|---|
        | `build_tool_bundle(provider)` | Four tool definitions for `messages.create(tools=...)` |
        | `build_system_prompt_addendum(provider)` | System prompt fragment listing available skills |
        | `dispatch_tool_use(provider, name, input)` | Handle a single `tool_use` content block |
        | `dispatch(provider, response)` | Handle all tool_use blocks in a Message response |
        """
    )
    return ()


@app.cell
def _():
    from skillspec_serve_anthropic.adapter import (
        build_system_prompt_addendum as anth_build_system,
    )
    from skillspec_serve_anthropic.adapter import (
        build_tool_bundle as anth_build_tools,
    )
    from skillspec_serve_anthropic.adapter import (
        dispatch_tool_use as anth_dispatch,
    )

    return anth_build_system, anth_build_tools, anth_dispatch


@app.cell
async def _(FIXTURES_ROOT, SkillsProviderBuilder, anth_build_system, anth_build_tools, mo):
    import json as _json

    anth_provider = SkillsProviderBuilder().add_file_source(FIXTURES_ROOT).build()
    _anth_tools = anth_build_tools(anth_provider)
    _anth_system = await anth_build_system(anth_provider)

    mo.md(
        f"""
        ### Tool bundle — `build_tool_bundle(provider)`

        ```python
        tools = build_tool_bundle(provider)
        # {len(_anth_tools)} definitions → pass directly to client.messages.create(tools=tools)
        ```

        Tool names: `{[t["name"] for t in _anth_tools]}`

        `list_skills` definition:
        ```json
        {_json.dumps(_anth_tools[0], indent=2)}
        ```

        ### System prompt addendum:
        ```
        {_anth_system}
        ```
        """
    )
    return (anth_provider,)


@app.cell
async def _(anth_dispatch, anth_provider, mo):
    _list_r = await anth_dispatch(anth_provider, "list_skills", {})
    _load_r = await anth_dispatch(anth_provider, "load_skill", {"name": "valid-skill"})
    _err_r = await anth_dispatch(anth_provider, "load_skill", {"name": "no-such-skill"})
    _unk_r = await anth_dispatch(anth_provider, "mystery_tool", {})

    mo.md(
        f"""
        ### Dispatching — `dispatch_tool_use(provider, name, input)`

        ```python
        # list_skills
        result = await dispatch_tool_use(provider, "list_skills", {{}})
        # → {_list_r}

        # load_skill (found)
        result = await dispatch_tool_use(provider, "load_skill", {{"name": "valid-skill"}})
        # → [TextContent block with JSON payload of name/description/content/resources/scripts]

        # load_skill (not found) — returns error text, never raises
        result = await dispatch_tool_use(provider, "load_skill", {{"name": "no-such-skill"}})
        # → {_err_r}

        # unknown tool
        result = await dispatch_tool_use(provider, "mystery_tool", {{}})
        # → {_unk_r}
        ```

        Errors are returned as `text` content blocks so the conversation loop never crashes.
        """
    )
    return ()


# ── OPENAI ADAPTER ─────────────────────────────────────────────────────────────


@app.cell
def _(mo):
    mo.md("## OpenAI Responses Adapter")
    return ()


@app.cell
def _():
    from skillspec_serve_openai.adapter import (
        build_system_prompt_addendum as openai_build_system,
    )
    from skillspec_serve_openai.adapter import (
        build_tool_bundle as openai_build_tools,
    )
    from skillspec_serve_openai.adapter import (
        dispatch_function_call as openai_dispatch,
    )

    return openai_build_system, openai_build_tools, openai_dispatch


@app.cell
async def _(FIXTURES_ROOT, SkillsProviderBuilder, mo, openai_build_system, openai_build_tools):
    import json as _json2

    openai_provider = SkillsProviderBuilder().add_file_source(FIXTURES_ROOT).build()
    _oa_tools = openai_build_tools(openai_provider)
    _oa_system = await openai_build_system(openai_provider)

    mo.md(
        f"""
        ### Tool bundle — `build_tool_bundle(provider)` (OpenAI format)

        ```python
        tools = build_tool_bundle(provider)
        # {len(_oa_tools)} definitions → pass to client.responses.create(tools=tools)
        ```

        `run_skill_script` definition:
        ```json
        {_json2.dumps(_oa_tools[3], indent=2)}
        ```

        ### System prompt addendum:
        ```
        {_oa_system}
        ```
        """
    )
    return (openai_provider,)


@app.cell
async def _(mo, openai_dispatch, openai_provider):
    _list_out = await openai_dispatch(openai_provider, "list_skills", {})
    _err_out = await openai_dispatch(openai_provider, "load_skill", {"name": "missing"})

    mo.md(
        f"""
        ### Dispatching — `dispatch_function_call(provider, name, arguments)`

        ```python
        # list_skills → JSON string
        out = await dispatch_function_call(provider, "list_skills", {{}})
        # → {_list_out!r}

        # error: not found → JSON error envelope (never raises)
        out = await dispatch_function_call(provider, "load_skill", {{"name": "missing"}})
        # → {_err_out!r}
        ```

        Unlike the Anthropic adapter (which returns content blocks), the OpenAI adapter
        always returns a plain string — errors are JSON envelopes with `"type"` and `"error"`.
        """
    )
    return ()


# ── ERROR HIERARCHY ────────────────────────────────────────────────────────────


@app.cell
def _(mo):
    mo.md("## Error Hierarchy")
    return ()


@app.cell
async def _(
    ApprovalDeniedError,
    Approval,
    InlineScript,
    ResourceNotFoundError,
    ScriptExecutionError,
    Skill,
    SkillFrontmatter,
    SkillNotFoundError,
    SkillsProviderBuilder,
    mo,
):
    def _boom(x: int) -> int:
        raise RuntimeError("disk full")

    _err_skill = Skill(
        frontmatter=SkillFrontmatter(name="err-demo", description="Error demonstration"),
        content="...",
        scripts=[InlineScript(_boom, name="boom")],
        origin="inline:err-demo",
    )

    async def _deny_all(skill, script, arguments):
        return Approval.deny(reason="all scripts blocked")

    _err_provider = (
        SkillsProviderBuilder().add_inline_skills(_err_skill).with_approval(_deny_all).build()
    )

    _caught = []
    for _name, _coro in [
        ("SkillNotFoundError", lambda: _err_provider.load_skill("nonexistent")),
        ("ResourceNotFoundError", lambda: _err_provider.read_resource("err-demo", "no-res")),
        ("ScriptExecutionError", lambda: _err_provider.run_script("err-demo", "boom", {"x": 1})),
        ("ApprovalDeniedError", lambda: _err_provider.run_script("err-demo", "boom", {})),
    ]:
        try:
            await _coro()
        except (
            SkillNotFoundError,
            ResourceNotFoundError,
            ScriptExecutionError,
            ApprovalDeniedError,
        ) as _e:
            _caught.append({"raised": type(_e).__name__, "message": str(_e)})

    mo.md(
        f"""
        ### Exception hierarchy

        ```
        SkillspecError
        ├── SkillValidationError    — invalid SKILL.md frontmatter (name missing, etc.)
        ├── SkillNotFoundError      — load_skill / run_script on unknown name
        ├── ResourceNotFoundError   — read_resource / run_script on unknown resource/script
        ├── ScriptExecutionError    — script raised an exception (original in __cause__)
        └── ApprovalDeniedError     — approval callback returned Approval.deny()
        ```

        All inherit from `SkillspecError` so callers can catch broadly or narrowly:

        ```python
        try:
            await provider.run_script(...)
        except ApprovalDeniedError as e:
            handle_denial(e.reason)
        except ScriptExecutionError as e:
            log_error(e.__cause__)
        except SkillspecError:
            pass  # broad fallback
        ```

        Errors triggered:

        {mo.ui.table(_caught)}
        """
    )
    return ()


# ── BUILDER CHEAT SHEET ────────────────────────────────────────────────────────


@app.cell
def _(mo):
    mo.md(
        """
        ## Builder Cheat Sheet

        ```python
        from skillspec.builder import SkillsProviderBuilder

        provider = (
            SkillsProviderBuilder()

            # Sources — one or more, aggregated in declaration order
            .add_file_source("./skills/", script_runner=SubprocessRunner())
            .add_inline_skills(skill_a, skill_b)
            .add_http_source("https://catalog.example.com/skills.json")
            .add_source(my_custom_source)   # any SkillsSource

            # Cross-cutting behaviors — builder applies them in a fixed order
            .with_deduplication()                            # first-wins, case-insensitive
            .with_filter(lambda s: "prod" in s.frontmatter.metadata)
            .with_approval(my_async_approval_callback)       # gates run_script
            .with_audit(lambda event, fields: log(event))    # list / read / run events
            .with_cache(ttl_seconds=300)                     # outermost layer

            .build()   # → SkillsProvider
        )

        # Progressive disclosure
        summaries = await provider.list_skills()                         # [SkillSummary]
        skill     = await provider.load_skill("name")                   # Skill
        content   = await provider.read_resource("name", "resource")    # ResourceContent
        result    = await provider.run_script("name", "script", {})     # Any

        # Serve via Anthropic Messages API
        from skillspec_serve_anthropic.adapter import build_tool_bundle, dispatch_tool_use
        tools  = build_tool_bundle(provider)                       # list[ToolDefinition]
        result = await dispatch_tool_use(provider, name, input)    # list[ContentBlock]

        # Serve via OpenAI Responses API
        from skillspec_serve_openai.adapter import build_tool_bundle, dispatch_function_call
        tools  = build_tool_bundle(provider)                             # list[ToolDefinition]
        result = await dispatch_function_call(provider, name, arguments) # str

        # Serve via MCP
        from skillspec_serve_mcp import build_mcp_server
        server = build_mcp_server(provider, name="my-server")
        server.run()   # stdio MCP server
        ```
        """
    )
    return ()


if __name__ == "__main__":
    app.run()
