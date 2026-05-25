"""OpenAI Responses API adapter.

Surface (four function tools): list_skills, load_skill,
read_skill_resource, run_skill_script.

Function-call results returned as function_call_output items.
"""

from __future__ import annotations

import json
from typing import Any

from skillspec.errors import SkillspecError
from skillspec.models import BlobContent
from skillspec.provider import SkillsProvider

ToolDefinition = dict[str, Any]


def build_tool_bundle(provider: SkillsProvider) -> list[ToolDefinition]:
    """Return the four function-tool definitions in OpenAI Responses format."""
    return [
        {
            "type": "function",
            "name": "list_skills",
            "description": "List available skills (name + description).",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
        {
            "type": "function",
            "name": "load_skill",
            "description": "Load the full instructions and manifest for a skill.",
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string"}},
                "required": ["name"],
            },
        },
        {
            "type": "function",
            "name": "read_skill_resource",
            "description": "Read a supplementary resource bundled with a skill.",
            "parameters": {
                "type": "object",
                "properties": {
                    "skill_name": {"type": "string"},
                    "resource_name": {"type": "string"},
                },
                "required": ["skill_name", "resource_name"],
            },
        },
        {
            "type": "function",
            "name": "run_skill_script",
            "description": "Execute a script bundled with a skill.",
            "parameters": {
                "type": "object",
                "properties": {
                    "skill_name": {"type": "string"},
                    "script_name": {"type": "string"},
                    "arguments": {"type": "object"},
                },
                "required": ["skill_name", "script_name"],
            },
        },
    ]


async def build_system_prompt_addendum(provider: SkillsProvider) -> str:
    """Return a system-prompt addendum listing available skills."""
    summaries = await provider.list_skills()
    lines = ["Available skills:"]
    for s in summaries:
        lines.append(f"- {s.name}: {s.description}")
    return "\n".join(lines)


async def dispatch_function_call(
    provider: SkillsProvider,
    name: str,
    arguments: dict[str, Any],
) -> str:
    """Dispatch a single function call to the provider. Returns stringified output."""
    try:
        if name == "list_skills":
            summaries = await provider.list_skills()
            return json.dumps([{"name": s.name, "description": s.description} for s in summaries])

        elif name == "load_skill":
            skill = await provider.load_skill(arguments["name"])
            return json.dumps(
                {
                    "name": skill.frontmatter.name,
                    "description": skill.frontmatter.description,
                    "content": skill.content,
                    "resources": [
                        {"name": r.name, "description": r.description} for r in skill.resources
                    ],
                    "scripts": [
                        {"name": s.name, "description": s.description} for s in skill.scripts
                    ],
                }
            )

        elif name == "read_skill_resource":
            content = await provider.read_resource(
                arguments["skill_name"], arguments["resource_name"]
            )
            if isinstance(content, BlobContent):
                return json.dumps(
                    {
                        "type": "blob",
                        "mime_type": content.mime_type,
                        "size": len(content.data),
                    }
                )
            return content.text

        elif name == "run_skill_script":
            result = await provider.run_script(
                arguments["skill_name"],
                arguments["script_name"],
                arguments.get("arguments") or {},
            )
            return json.dumps(result) if not isinstance(result, str) else result

        else:
            return json.dumps({"error": f"Unknown function: {name}", "type": "UnknownFunction"})

    except SkillspecError as e:
        return json.dumps({"error": str(e), "type": type(e).__name__})


async def dispatch(
    provider: SkillsProvider,
    response: Any,
) -> list[dict[str, Any]]:
    """Process every function_call item in a Responses API response."""
    output_items = response.output if hasattr(response, "output") else response.get("output", [])
    results = []
    for item in output_items:
        item_type = item.get("type") if isinstance(item, dict) else getattr(item, "type", None)
        if item_type != "function_call":
            continue
        call_id = item.get("call_id") if isinstance(item, dict) else getattr(item, "call_id", None)
        func_name = item.get("name") if isinstance(item, dict) else getattr(item, "name", None)
        raw_args = (
            item.get("arguments") if isinstance(item, dict) else getattr(item, "arguments", "{}")
        )
        arguments = json.loads(raw_args) if isinstance(raw_args, str) else (raw_args or {})
        if func_name is None:
            continue

        output = await dispatch_function_call(provider, func_name, arguments)
        results.append(
            {
                "type": "function_call_output",
                "call_id": call_id,
                "output": output,
            }
        )
    return results
