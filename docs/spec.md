# `skillspec`: A Framework-Agnostic Library for Serving Agent Skills

**Status:** Implemented
**Date:** 2026-05-23
**Spec version:** 0.2.0

---

## 1. Motivation

The [Agent Skills standard](https://agentskills.io) has been adopted by 30+ agent
products, but the implementations diverge in three important ways:

1. **Loader code is locked inside each agent framework.** MAF's `AgentSkillsProvider`
   only serves MAF agents. Strands' plugin only serves Strands. Each framework
   re-implements progressive disclosure, frontmatter parsing, and source
   composition from scratch.
2. **Most loaders assume filesystem-only skills.** Skills authored in code, fetched
   from a registry, generated per-session, or stored in object storage require
   bespoke glue.
3. **Cross-cutting concerns** (filtering, caching, deduplication, approval gating,
   audit logging) are either missing or hardcoded into the provider.

The result: a portable *file format* sitting on top of non-portable *runtimes*. A
SKILL.md folder travels; the code that serves it does not.

`skillspec` is a Python library that closes that gap. It provides a rigorous,
typed, framework-agnostic interface for loading, composing, filtering, and
serving Agent Skills to any agent that can call tools — whether that's via the
Anthropic SDK, OpenAI's Responses API, LangGraph, an MCP client, or a homegrown
harness.

## 2. Goals and non-goals

### Goals

- A single source of truth for the Agent Skills specification in Python, with
  validation, typed models, and clear extension points.
- First-class support for **multiple skill origins**: filesystem, code,
  in-memory, HTTPS, package registries, databases.
- **Composable cross-cutting concerns** as decorators: filtering, caching,
  deduplication, approval, audit, rate limiting.
- **Four serving surfaces** out of the box: a Python API, a FastMCP server, an
  Anthropic Messages adapter, and an OpenAI Responses adapter. Any agent
  framework can be added without modifying the core.
- **Sandbox-agnostic script execution.** The library defines the protocol;
  callers supply the runner (subprocess, Docker, Modal, Colab, WASM, Lambda).
- **Strict typing.** Pydantic models throughout, mypy-strict clean.

### Non-goals

- Not a new spec. `skillspec` implements the existing agentskills.io standard;
  any deviations are extensions in a reserved namespace.
- Not an agent framework. It does not own conversation state, model calls, or
  orchestration.
- Not a skill *authoring* tool. Skill creation, linting, and packaging are
  separate concerns that can be built on top.

## 3. Design principles

1. **Skills are values, not files.** A `Skill` is a Pydantic model. Filesystem
   layout is one materialization; database rows, generated content, and remote
   blobs are equally valid.
2. **Composition over configuration.** Behavior is built up by wrapping sources
   in decorators, not by passing flags to a monolithic provider.
3. **Progressive disclosure is the contract.** The library guarantees the
   three-stage discovery → activation → execution flow regardless of source.
4. **Bring your own executor.** The library never decides how a script runs. It
   defines the `ScriptRunner` protocol and routes invocations through it.
5. **Transport-independent.** The same `SkillsProvider` instance can simultaneously
   back a Python API, an MCP server, and an Anthropic tool bundle.

## 4. Architecture

### 4.1 Type hierarchy

```
SkillsSource (Protocol)
├── FileSkillsSource         filesystem discovery of SKILL.md
├── InMemorySkillsSource     programmatic skills held in memory
├── HttpSkillsSource         skills fetched from an HTTPS catalog
├── RegistrySkillsSource     skills resolved from a package registry
└── DelegatingSkillsSource (abstract)
    ├── AggregatingSkillsSource    merges multiple sources
    ├── FilteringSkillsSource      predicate-based inclusion/exclusion
    ├── CachingSkillsSource        TTL or load-once caching
    ├── DeduplicatingSkillsSource  resolves name collisions
    ├── ApprovalSkillsSource       gates script execution on human approval
    └── AuditingSkillsSource       emits structured events for every operation

Skill (BaseModel)
├── frontmatter: SkillFrontmatter
├── content: str               raw SKILL.md body
├── resources: list[Resource]
└── scripts: list[Script]

Resource (Protocol)
├── FileResource               file on disk
├── InlineResource             static value or callable
├── HttpResource               remote blob
└── (user-defined subclasses)

Script (Protocol)
├── FileScript                 file + executor
├── InlineScript               Python callable
└── (user-defined subclasses)

SkillsProvider                 the orchestrator
ScriptRunner (Protocol)        how scripts actually execute
```

### 4.2 Core models

```python
from __future__ import annotations
from typing import Annotated, Literal, Protocol, runtime_checkable
from pydantic import BaseModel, Field

class SkillFrontmatter(BaseModel):
    name: str
    description: str
    version: str | None = None
    license: str | None = None
    allowed_tools: list[str] | None = None
    compatibility: str | None = None
    metadata: dict[str, object] = Field(default_factory=dict)

class Skill(BaseModel):
    frontmatter: SkillFrontmatter
    content: str
    resources: list["Resource"] = Field(default_factory=list)
    scripts: list["Script"] = Field(default_factory=list)
    origin: str  # debugging breadcrumb: e.g. "file:/skills/foo", "http://...", "inline:bar"

class TextContent(BaseModel):
    type: Literal["text"] = "text"
    text: str
    mime_type: str = "text/plain"

class BlobContent(BaseModel):
    type: Literal["blob"] = "blob"
    data: bytes
    mime_type: str  # e.g. "application/pdf", "image/png", "application/wasm"

# Discriminated union returned by Resource.read
ResourceContent = Annotated[
    TextContent | BlobContent,
    Field(discriminator="type"),
]

@runtime_checkable
class Resource(Protocol):
    name: str
    description: str | None
    async def read(self) -> ResourceContent: ...

@runtime_checkable
class Script(Protocol):
    name: str
    description: str | None
    parameters_schema: dict[str, object] | None
    async def run(self, skill: Skill, arguments: dict[str, object]) -> object: ...

@runtime_checkable
class SkillsSource(Protocol):
    async def list_skills(self) -> list[Skill]: ...

@runtime_checkable
class ScriptRunner(Protocol):
    async def __call__(
        self,
        skill: Skill,
        script: Script,
        arguments: dict[str, object],
    ) -> object: ...
```

### 4.3 The provider

`SkillsProvider` is the only object an agent interacts with. It wraps a
`SkillsSource` and exposes the three progressive-disclosure operations:

```python
class SkillsProvider:
    def __init__(self, source: SkillsSource): ...

    async def list_skills(self) -> list[SkillSummary]:
        """Stage 1: discovery. Returns name + description only."""

    async def load_skill(self, name: str) -> SkillBody:
        """Stage 2: activation. Returns full instructions + resource/script manifests."""

    async def read_resource(self, skill_name: str, resource_name: str) -> ResourceContent:
        """Stage 3a: read a supplementary resource."""

    async def run_script(
        self,
        skill_name: str,
        script_name: str,
        arguments: dict[str, object],
    ) -> object:
        """Stage 3b: execute a bundled script."""
```

The provider is deliberately thin. All policy (filtering, caching, approval)
lives in the source it wraps.

### 4.4 The builder

For ergonomic setup, a fluent builder composes sources without the user needing
to know the decorator class names:

```python
provider = (
    SkillsProviderBuilder()
    .add_file_source("./skills", script_runner=subprocess_runner)
    .add_file_source("~/.config/agent/skills")
    .add_inline_skills(my_runtime_skill)
    .add_http_source("https://skills.example.com/catalog")
    .with_filter(lambda s: not s.frontmatter.name.startswith("internal-"))
    .with_cache(ttl_seconds=300)
    .with_deduplication(strategy="first-wins")
    .with_approval(callback=human_approval_handler)
    .with_audit(emitter=structlog_emitter)
    .build()
)
```

The builder produces a single composed `SkillsSource` and wraps it in a
`SkillsProvider`. Advanced users can skip the builder and assemble the object
graph directly.

## 5. Serving surfaces

A single `SkillsProvider` instance can be exposed simultaneously through any
combination of. Serving surfaces that receive a `BlobContent` response from
`read_resource` are responsible for appropriate serialization: the MCP adapter
returns it as a binary resource blob; the Anthropic adapter wraps image MIME
types as `image` content blocks and returns an error for unsupported types;
the OpenAI adapter follows the same pattern. Authors should keep binary assets
under 1 MB and reference larger assets via `HttpResource` instead.

### 5.1 Python API

```python
provider = SkillsProviderBuilder().add_file_source("./skills").build()
summaries = await provider.list_skills()
body = await provider.load_skill("pdf-extract")
```

### 5.2 FastMCP server

```python
from skillspec.serve.mcp import build_mcp_server

server = build_mcp_server(provider)
server.run()
```

This exposes `list_skills`, `load_skill`, `read_skill_resource`, and
`run_skill_script` as MCP tools, making the provider usable from Claude Code,
Claude Desktop, Cursor, or any MCP client.

### 5.3 Anthropic SDK tool bundle

```python
from skillspec.serve.anthropic import build_tool_bundle, dispatch

tools = build_tool_bundle(provider)
response = await client.messages.create(model="...", tools=tools, messages=[...])
tool_result = await dispatch(provider, response)
```

This generates Anthropic-format tool definitions and a single dispatcher that
routes `tool_use` blocks back into the provider.

### 5.4 OpenAI Responses tool bundle

Symmetric to 5.3, for the OpenAI ecosystem.

### 5.5 Adapter protocol

For any framework not directly supported, the library exposes a small adapter
protocol so third parties can publish `skillspec-langgraph`,
`skillspec-strands`, etc., without modifying the core.

## 6. Script execution

The library never executes a script directly. Instead, every file-based script
is paired with a `ScriptRunner`, supplied at source-construction time or
overridden per-skill. Built-in runners ship as optional extras:

- `skillspec[subprocess]` — runs scripts as local subprocesses with timeout,
  working-directory isolation, and env scrubbing.
- `skillspec[docker]` — runs each script in a fresh container.
- `skillspec[modal]` — runs scripts as Modal functions.
- `skillspec[wasm]` — runs scripts in a WASI sandbox.

Each runner is a single class implementing the `ScriptRunner` protocol. Adding
a new sandbox is a 50-line file.

Inline (Python) scripts execute in-process via a `PythonRunner` that takes a
callable. There is no security boundary for inline scripts — they are trusted
by construction.

## 7. Approval and audit

Two decorator sources implement governance:

`ApprovalSkillsSource` wraps every `Script.run` call in an `await
callback(skill, script, arguments)` step. The callback returns `Approval.allow`,
`Approval.deny`, or `Approval.modify(arguments)`. Built-in callbacks include
`always_allow`, `always_deny`, `cli_prompt`, and `webhook`.

`AuditingSkillsSource` emits a structured event for every operation (list,
load, read, run, approve, deny) to a pluggable `AuditEmitter`. Default
emitters: `structlog`, `opentelemetry`, `jsonl_file`.

## 8. Stack and packaging

`skillspec` is built on the following stack, chosen for type safety, async
ergonomics, and minimal transitive dependencies:

- **uv** for project and dependency management.
- **Pydantic v2** for all models, with `model_config = ConfigDict(frozen=True)`
  on value types.
- **pydantic-settings** for environment-driven configuration of built-in
  runners and emitters.
- **structlog** for structured logging; **OpenTelemetry** for tracing.
- **FastMCP** for the MCP serving surface.
- **anyio** for async primitives so the library works on asyncio and trio.
- **Typer** for the optional `skillspec` CLI (list, validate, serve).
- **ruff** + **mypy --strict** + **pytest-asyncio** for QA.

The project is laid out as a uv workspace:

```
skillspec/
├── packages/
│   ├── skillspec-core/         models, sources, provider, builder
│   ├── skillspec-runners/      subprocess, docker, modal, wasm runners
│   ├── skillspec-serve-mcp/    FastMCP integration
│   ├── skillspec-serve-anthropic/   Anthropic SDK adapter
│   ├── skillspec-serve-openai/      OpenAI Responses adapter
│   └── skillspec-cli/          Typer CLI
├── pyproject.toml              workspace root
└── tests/
```

`pip install skillspec` pulls core only. Serving surfaces and runners are
opt-in extras: `pip install "skillspec[mcp,anthropic,docker]"`.

## 9. Compliance with the Agent Skills standard

`skillspec` is a strict superset of the agentskills.io specification:

- File layout (`SKILL.md` + frontmatter + `scripts/`, `references/`, `assets/`)
  is parsed exactly as specified.
- The three model-facing tools (`load_skill`, `read_skill_resource`,
  `run_skill_script`) match the standard's signatures.
- Progressive disclosure semantics (advertise → load → read/run) are
  preserved across every source type.

Extensions — programmatic skills, HTTPS sources, approval gating, audit events
— live in a reserved `x-skillspec` namespace in frontmatter and are
opt-in for consumers.

## 10. Comparison with existing implementations

| Capability                          | MAF | Strands | Anthropic SDK | `skillspec` |
| ----------------------------------- | --- | ------- | ------------- | ----------- |
| File-based skills                   | ✓   | ✓       | ✓             | ✓           |
| Programmatic skills                 | ✓   | ✓       | ✗             | ✓           |
| HTTPS / remote sources              | ext | ✓       | ✗             | ✓           |
| Pluggable script runners            | ✓   | byo     | ✗             | ✓           |
| Decorator-based composition         | ✓   | ✗       | ✗             | ✓           |
| Approval gating                     | ✓   | ✗       | ✗             | ✓           |
| Structured audit events             | ext | ✗       | ✗             | ✓           |
| Framework-agnostic                  | ✗   | ✗       | ✗             | ✓           |
| MCP serving surface                 | ✗   | ✗       | ✗             | ✓           |
| Multiple SDK adapters               | ✗   | ✗       | n/a           | ✓           |

(✓ = first-class, ext = available via extension, byo = bring-your-own,
 ✗ = not supported.)

## 11. Decided questions

1. **Resource content type** — `Resource.read` returns a discriminated
   `ResourceContent` union (`TextContent | BlobContent`). Binary assets are
   supported first-class; serving surfaces degrade gracefully for unsupported
   MIME types. Authors should keep bundled binaries under 1 MB and use
   `HttpResource` for larger assets.
2. **Streaming script output** — `Script.stream` returning an async iterator is
   a documented future enhancement. It is not on the current roadmap.
3. **Skill versioning and deduplication** — Deduplication is first-wins by
   name (case-insensitive). The `DeduplicatingSkillsSource` logs a warning for
   every skipped duplicate. Semver-aware resolution is a possible future
   decorator but is not planned.
4. **Cross-skill references** — One skill invoking another's script is deferred.
   The design is acknowledged as powerful but introduces a dependency graph that
   complicates approval and audit. Revisit in v2.
5. **Capability enforcement** — The `allowed-tools` frontmatter field remains
   informational. `skillspec` does not enforce tool access at the
   `SkillsProvider` boundary.

## 12. Implementation history

The library was developed in a single cohesive pass covering: core models and
parser; all six decorator sources; file, inline, and HTTP sources; the provider
and builder; subprocess, Python, Docker, Modal, and WASM runners; the FastMCP
server; Anthropic and OpenAI adapters; the Typer CLI; and a cross-package
conformance suite. All components are implemented and the test suite is green.

## 13. Summary

`skillspec` makes the Agent Skills standard portable in practice, not just on
paper. It treats skills as values, composes behavior via decorators, leaves
sandboxing to the caller, and serves the same provider through multiple
transports. The result is a library you can drop into any agent stack — or
into no agent stack at all — and get the same rigorous skill semantics.
