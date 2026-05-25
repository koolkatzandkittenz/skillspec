# skillspec-cli

Command-line interface for skillspec.

## Install

### As a uv tool (once published to PyPI)

Install `skillspec` globally so it's available on your PATH without activating
any project environment:

```bash
uv tool install skillspec-cli           # core CLI
uv tool install "skillspec-cli[mcp]"    # adds `serve mcp`
uv tool install "skillspec-cli[all]"    # all serving surfaces
```

To upgrade later:

```bash
uv tool upgrade skillspec-cli
```

### As a project dependency

Add it to your project and invoke via `uv run`:

```bash
uv add skillspec-cli                  # core CLI
uv add "skillspec-cli[mcp]"           # adds `serve mcp`
uv add "skillspec-cli[all]"           # all serving surfaces

uv run skillspec --help
```

### Local / workspace development

From the workspace root, no install step needed — `uv sync` wires up the
workspace packages automatically:

```bash
uv sync --all-packages
uv run skillspec --help
```

---

## Getting started

### 1. List skills in a directory

Point `skillspec list` at any directory tree that contains `SKILL.md` folders:

```bash
skillspec list ./skills
```

```
           Skills
┏━━━━━━━━━━━━━┳━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
┃ Name        ┃ Description                ┃
┡━━━━━━━━━━━━━╇━━━━━━━━━━━━━━━━━━━━━━━━━━━━┩
│ pdf-extract │ Extract text from PDFs     │
│ greet       │ Greets the user warmly.    │
└─────────────┴────────────────────────────┘
```

### 2. Validate your skills

Check that every `SKILL.md` under a path parses cleanly. Exits non-zero on
any error — useful in CI:

```bash
skillspec validate ./skills
# All skills valid.
```

### 3. Inspect a skill

Render a skill's frontmatter and full instructions to the terminal:

```bash
skillspec show ./skills pdf-extract
```

### 4. Run a script

Execute a bundled script and get JSON output. Arguments can be passed as
`KEY=VALUE` pairs or as a single JSON blob:

```bash
# key=value pairs
skillspec run ./skills pdf-extract extract --arg file=./report.pdf

# JSON blob (useful when values contain spaces or nested structure)
skillspec run ./skills pdf-extract extract --json '{"file": "./report.pdf"}'
```

Output is printed as JSON to stdout, making it easy to pipe into `jq` or
other tools.

### 5. Serve via MCP

Expose all skills in a directory as MCP tools over stdio. Any MCP client
(Claude Code, Claude Desktop, Cursor, etc.) can connect:

```bash
skillspec serve mcp ./skills
```

Pass `--name` to customise the server name shown to clients:

```bash
skillspec serve mcp ./skills --name my-skills
```

Requires the `[mcp]` extra (`uv tool install "skillspec-cli[mcp]"`).

---

## Command reference

```
skillspec list <path>
skillspec validate <path>
skillspec show <path> <name>
skillspec run <path> <name> <script>
  [--arg KEY=VALUE ...]   pass arguments one at a time
  [--json '{...}']        pass all arguments as a JSON object
skillspec serve mcp <path> [--name NAME]
```
