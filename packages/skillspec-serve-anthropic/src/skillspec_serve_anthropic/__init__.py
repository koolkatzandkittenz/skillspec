"""skillspec-serve-anthropic — Anthropic Messages API adapter.

Exposes a SkillsProvider as a tool bundle compatible with anthropic.Anthropic
client.messages.create(tools=...). Dispatch maps tool_use blocks back to
the provider.
"""

from skillspec_serve_anthropic.adapter import (
    build_system_prompt_addendum,
    build_tool_bundle,
    dispatch,
    dispatch_tool_use,
)

__version__ = "0.0.1"

__all__ = [
    "__version__",
    "build_system_prompt_addendum",
    "build_tool_bundle",
    "dispatch",
    "dispatch_tool_use",
]
