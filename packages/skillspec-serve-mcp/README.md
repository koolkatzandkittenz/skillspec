# skillspec-serve-mcp

Expose a `SkillsProvider` as a FastMCP server.

```python
from skillspec import SkillsProviderBuilder
from skillspec_serve_mcp import build_mcp_server

provider = SkillsProviderBuilder().add_file_source("./skills").build()
server = build_mcp_server(provider, name="my-skills")
server.run()  # or server.run_stdio_async() inside an asyncio loop
```

Any MCP client (Claude Code, Claude Desktop, Cursor, etc.) can then call
`list_skills`, `load_skill`, `read_skill_resource`, and `run_skill_script`
as tools.
