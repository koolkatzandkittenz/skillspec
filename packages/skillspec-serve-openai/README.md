# skillspec-serve-openai

OpenAI Responses API adapter for skillspec.

```python
from openai import AsyncOpenAI
from skillspec import SkillsProviderBuilder
from skillspec_serve_openai import (
    build_tool_bundle, build_system_prompt_addendum, dispatch,
)

provider = SkillsProviderBuilder().add_file_source("./skills").build()
tools = build_tool_bundle(provider)
addendum = await build_system_prompt_addendum(provider)

client = AsyncOpenAI()
response = await client.responses.create(
    model="gpt-5",
    instructions=f"You are a helpful assistant.\n\n{addendum}",
    tools=tools,
    input=[{"role": "user", "content": "Process this PDF for me."}],
)

# Hand function_calls back to the provider:
function_outputs = await dispatch(provider, response)
# Send these as input items in the next turn.
```
