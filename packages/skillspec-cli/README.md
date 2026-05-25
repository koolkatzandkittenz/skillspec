# skillspec-cli

Command-line interface for skillspec.

## Install

```bash
pip install skillspec-cli                  # core CLI
pip install "skillspec-cli[mcp]"           # adds `serve mcp`
pip install "skillspec-cli[all]"           # all serving surfaces
```

## Commands

```
skillspec list <path>                       # list skills in a directory
skillspec validate <path>                   # validate SKILL.md files
skillspec show <path> <name>                # render a skill's body
skillspec run <path> <name> <script>        # execute a bundled script
  [--arg key=value ...] [--json '{...}']
skillspec serve mcp <path> [--name NAME]    # run a FastMCP stdio server
```

## Example

```bash
$ skillspec list ./skills
┃ Name        ┃ Description                ┃ Version ┃
│ pdf-extract │ Extract text from PDFs     │ 1.2.0   │
│ greet       │ Greets the user warmly.    │ 1.0.0   │

$ skillspec run ./skills pdf-extract extract --arg file=./report.pdf
{"pages": 12, "text": "..."}
```
