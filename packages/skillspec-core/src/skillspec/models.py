"""Pydantic data models for skillspec.

These models are the canonical shape contract for the library. Code
implementing sources, the provider, and decorators should treat these as fixed.
"""

from __future__ import annotations

from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class TextContent(BaseModel):
    """Text resource content. Default MIME type is text/plain."""

    model_config = ConfigDict(frozen=True)

    type: Literal["text"] = "text"
    text: str
    mime_type: str = "text/plain"


class BlobContent(BaseModel):
    """Binary resource content. MIME type is required."""

    model_config = ConfigDict(frozen=True)

    type: Literal["blob"] = "blob"
    data: bytes
    mime_type: str


ResourceContent = Annotated[TextContent | BlobContent, Field(discriminator="type")]
"""Discriminated union returned by Resource.read.

Serving surfaces are responsible for serializing each variant appropriately.
See spec §5 for per-surface degradation rules.
"""


class SkillFrontmatter(BaseModel):
    """YAML frontmatter parsed from a SKILL.md file (or supplied programmatically).

    The agentskills.io spec mandates `name` and `description`. All other
    fields are optional. Unknown fields are accepted (extra='allow') and
    appear in model_dump(); the `metadata` field is a sidecar for callers
    who want to attach structured metadata programmatically.
    """

    model_config = ConfigDict(frozen=True, extra="allow")

    name: str = Field(min_length=1)
    description: str = Field(min_length=1)
    version: str | None = None
    license: str | None = None
    allowed_tools: list[str] | None = Field(default=None, alias="allowed-tools")
    compatibility: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class Skill(BaseModel):
    """A loaded skill, source-independent.

    `resources` and `scripts` hold opaque protocol-typed objects. They are
    not validated by Pydantic; sources are responsible for constructing
    valid Resource/Script instances.
    """

    model_config = ConfigDict(frozen=True, arbitrary_types_allowed=True)

    frontmatter: SkillFrontmatter
    content: str
    resources: list[Any] = Field(default_factory=list)
    scripts: list[Any] = Field(default_factory=list)
    origin: str = Field(
        description="Debug breadcrumb identifying where the skill came from, "
        "e.g. 'file:/skills/foo', 'http://...', 'inline:bar'."
    )


class SkillSummary(BaseModel):
    """Discovery-stage projection of a Skill: name + description only.

    Returned by SkillsProvider.list_skills() so agents can decide whether
    to load the full body without paying the full token cost up front.
    """

    model_config = ConfigDict(frozen=True)

    name: str
    description: str


class Approval(BaseModel):
    """Result of an approval callback for script execution.

    `decision` is one of "allow", "deny", or "modify".
    When "modify", `arguments` carries the modified argument dict that
    will be passed to the script instead of the original.
    """

    model_config = ConfigDict(frozen=True)

    decision: Literal["allow", "deny", "modify"]
    arguments: dict[str, Any] | None = None
    reason: str | None = None

    @classmethod
    def allow(cls, reason: str | None = None) -> Approval:
        return cls(decision="allow", reason=reason)

    @classmethod
    def deny(cls, reason: str | None = None) -> Approval:
        return cls(decision="deny", reason=reason)

    @classmethod
    def modify(cls, arguments: dict[str, Any], reason: str | None = None) -> Approval:
        return cls(decision="modify", arguments=arguments, reason=reason)
