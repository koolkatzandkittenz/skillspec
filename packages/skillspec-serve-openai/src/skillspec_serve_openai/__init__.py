"""skillspec-serve-openai — OpenAI Responses API adapter.

Mirrors the Anthropic adapter for the OpenAI ecosystem. Exposes a
SkillsProvider as four function-tools usable with the Responses API.
"""

from skillspec_serve_openai.adapter import (
    build_system_prompt_addendum,
    build_tool_bundle,
    dispatch,
    dispatch_function_call,
)

__version__ = "0.0.1"

__all__ = [
    "__version__",
    "build_system_prompt_addendum",
    "build_tool_bundle",
    "dispatch",
    "dispatch_function_call",
]
