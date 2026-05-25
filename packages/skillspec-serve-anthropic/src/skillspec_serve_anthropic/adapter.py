"""Anthropic Messages API adapter.

Surfaces four tools: list_skills, load_skill, read_skill_resource, run_skill_script.
"""

from __future__ import annotations

import base64
import json
from typing import Any

from skillspec.errors import SkillspecError
from skillspec.models import BlobContent
from skillspec.provider import SkillsProvider

ToolDefinition = dict[str, Any]
ContentBlock = dict[str, Any]


def build_tool_bundle(provider: SkillsProvider) -> list[ToolDefinition]:
    """Return the four tool definitions in Anthropic Messages format."""
    return [
        {
            "name": "list_skills",
            "description": (
                "List available skills (name + description). "
                "Call this first to discover what skills are available."
            ),
            "input_schema": {"type": "object", "properties": {}, "required": []},
        },
        {
            "name": "load_skill",
            "description": "Load the full instructions and manifest for a skill.",
            "input_schema": {
                "type": "object",
                "properties": {"name": {"type": "string", "description": "The skill name."}},
                "required": ["name"],
            },
        },
        {
            "name": "read_skill_resource",
            "description": "Read a supplementary resource (file/data) bundled with a skill.",
            "input_schema": {
                "type": "object",
                "properties": {
                    "skill_name": {"type": "string"},
                    "resource_name": {"type": "string"},
                },
                "required": ["skill_name", "resource_name"],
            },
        },
        {
            "name": "run_skill_script",
            "description": "Execute a script bundled with a skill.",
            "input_schema": {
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
    """Build a short text block listing every available skill."""
    summaries = await provider.list_skills()
    lines = ["Available skills (use load_skill to read full instructions):"]
    for s in summaries:
        lines.append(f"- {s.name}: {s.description}")
    return "\n".join(lines)


async def dispatch_tool_use(
    provider: SkillsProvider,
    tool_name: str,
    tool_input: dict[str, Any],
) -> list[ContentBlock]:
    """Dispatch a single tool_use to the provider and return content blocks."""
    try:
        if tool_name == "list_skills":
            summaries = await provider.list_skills()
            text = json.dumps([{"name": s.name, "description": s.description} for s in summaries])
            return [{"type": "text", "text": text}]

        elif tool_name == "load_skill":
            skill = await provider.load_skill(tool_input["name"])
            data = {
                "name": skill.frontmatter.name,
                "description": skill.frontmatter.description,
                "content": skill.content,
                "resources": [
                    {"name": r.name, "description": r.description} for r in skill.resources
                ],
                "scripts": [{"name": s.name, "description": s.description} for s in skill.scripts],
            }
            return [{"type": "text", "text": json.dumps(data)}]

        elif tool_name == "read_skill_resource":
            content = await provider.read_resource(
                tool_input["skill_name"], tool_input["resource_name"]
            )
            if isinstance(content, BlobContent):
                if content.mime_type.startswith("image/"):
                    return [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": content.mime_type,
                                "data": base64.b64encode(content.data).decode(),
                            },
                        }
                    ]
                return [
                    {"type": "text", "text": f"<binary content, mime_type={content.mime_type}>"}
                ]
            return [{"type": "text", "text": content.text}]

        elif tool_name == "run_skill_script":
            result = await provider.run_script(
                tool_input["skill_name"],
                tool_input["script_name"],
                tool_input.get("arguments") or {},
            )
            text = json.dumps(result) if not isinstance(result, str) else result
            return [{"type": "text", "text": text}]

        else:
            return [{"type": "text", "text": f"Unknown tool: {tool_name}"}]

    except SkillspecError as e:
        return [{"type": "text", "text": f"Error: {e}"}]


async def dispatch(
    provider: SkillsProvider,
    response: Any,
) -> list[dict[str, Any]]:
    """Process every tool_use in an Anthropic Message response."""
    content_blocks = (
        response.content if hasattr(response, "content") else response.get("content", [])
    )
    results = []
    for block in content_blocks:
        block_type = block.get("type") if isinstance(block, dict) else getattr(block, "type", None)
        if block_type != "tool_use":
            continue
        tool_use_id = block.get("id") if isinstance(block, dict) else getattr(block, "id", None)
        tool_name = block.get("name") if isinstance(block, dict) else getattr(block, "name", None)
        tool_input = block.get("input") if isinstance(block, dict) else getattr(block, "input", {})
        if tool_name is None:
            continue

        is_error = False
        try:
            content = await dispatch_tool_use(provider, tool_name, tool_input or {})
            # Check if the content indicates an error
            if content and content[0].get("text", "").startswith("Error:"):
                is_error = True
        except SkillspecError as e:
            content = [{"type": "text", "text": f"Error: {e}"}]
            is_error = True

        results.append(
            {
                "type": "tool_result",
                "tool_use_id": tool_use_id,
                "content": content,
                "is_error": is_error,
            }
        )
    return results
