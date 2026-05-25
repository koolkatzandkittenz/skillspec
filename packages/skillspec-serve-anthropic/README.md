# skillspec-serve-anthropic

Anthropic Messages API adapter for skillspec.

```python
import anthropic
from skillspec import SkillsProviderBuilder
from skillspec_serve_anthropic import (
    build_tool_bundle, build_system_prompt_addendum, dispatch,
)

provider = SkillsProviderBuilder().add_file_source("./skills").build()

tools = build_tool_bundle(provider)
addendum = await build_system_prompt_addendum(provider)

client = anthropic.AsyncAnthropic()
response = await client.messages.create(
    model="claude-opus-4-7",
    system=f"You are a helpful assistant.\n\n{addendum}",
    tools=tools,
    messages=[{"role": "user", "content": "Process this PDF for me."}],
)

# Hand tool_use blocks back to the provider:
tool_results = await dispatch(provider, response)
# tool_results is ready to send as the next user message's content.
```
