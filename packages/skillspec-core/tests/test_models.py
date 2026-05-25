"""Tests for skillspec.models.

These exercise the Pydantic models directly and serve as regression tests
for the canonical shape contract.
"""

from __future__ import annotations

import pytest
from pydantic import TypeAdapter, ValidationError
from skillspec.models import (
    Approval,
    BlobContent,
    ResourceContent,
    Skill,
    SkillFrontmatter,
    SkillSummary,
    TextContent,
)


class TestTextContent:
    def test_defaults(self) -> None:
        c = TextContent(text="hi")
        assert c.type == "text"
        assert c.mime_type == "text/plain"

    def test_immutable(self) -> None:
        c = TextContent(text="hi")
        with pytest.raises(ValidationError):
            c.text = "bye"  # type: ignore[misc]


class TestBlobContent:
    def test_requires_mime_type(self) -> None:
        with pytest.raises(ValidationError):
            BlobContent(data=b"x")  # type: ignore[call-arg]

    def test_immutable(self) -> None:
        c = BlobContent(data=b"x", mime_type="image/png")
        with pytest.raises(ValidationError):
            c.data = b"y"  # type: ignore[misc]


class TestResourceContentUnion:
    """The discriminated union is the heart of binary support."""

    def test_discriminates_text(self) -> None:
        adapter: TypeAdapter[ResourceContent] = TypeAdapter(ResourceContent)
        parsed = adapter.validate_python({"type": "text", "text": "hi"})
        assert isinstance(parsed, TextContent)

    def test_discriminates_blob(self) -> None:
        adapter: TypeAdapter[ResourceContent] = TypeAdapter(ResourceContent)
        parsed = adapter.validate_python(
            {"type": "blob", "data": b"\x00", "mime_type": "image/png"}
        )
        assert isinstance(parsed, BlobContent)

    def test_rejects_unknown_type(self) -> None:
        adapter: TypeAdapter[ResourceContent] = TypeAdapter(ResourceContent)
        with pytest.raises(ValidationError):
            adapter.validate_python({"type": "video", "data": b""})


class TestSkillFrontmatter:
    def test_minimal_valid(self) -> None:
        fm = SkillFrontmatter(name="x", description="y")
        assert fm.name == "x"

    def test_name_required_nonempty(self) -> None:
        with pytest.raises(ValidationError):
            SkillFrontmatter(name="", description="y")

    def test_description_required_nonempty(self) -> None:
        with pytest.raises(ValidationError):
            SkillFrontmatter(name="x", description="")

    def test_allowed_tools_alias(self) -> None:
        fm = SkillFrontmatter.model_validate(
            {"name": "x", "description": "y", "allowed-tools": ["bash"]}
        )
        assert fm.allowed_tools == ["bash"]

    def test_extra_fields_allowed(self) -> None:
        """Spec says unknown fields should be preserved, not rejected."""
        fm = SkillFrontmatter.model_validate(
            {"name": "x", "description": "y", "custom-field": "value"}
        )
        # extra='allow' means extras live on the model
        assert getattr(fm, "custom-field") == "value" or "custom-field" in fm.model_dump()


class TestSkill:
    def test_origin_required(self) -> None:
        with pytest.raises(ValidationError):
            Skill(  # type: ignore[call-arg]
                frontmatter=SkillFrontmatter(name="x", description="y"),
                content="body",
            )

    def test_defaults_for_resources_and_scripts(self) -> None:
        s = Skill(
            frontmatter=SkillFrontmatter(name="x", description="y"),
            content="body",
            origin="inline:test",
        )
        assert s.resources == []
        assert s.scripts == []


class TestSkillSummary:
    def test_minimal(self) -> None:
        s = SkillSummary(name="x", description="y")
        assert s.name == "x"


class TestApproval:
    def test_allow_factory(self) -> None:
        a = Approval.allow()
        assert a.decision == "allow"
        assert a.arguments is None

    def test_deny_factory(self) -> None:
        a = Approval.deny("not safe")
        assert a.decision == "deny"
        assert a.reason == "not safe"

    def test_modify_factory(self) -> None:
        a = Approval.modify({"safe_arg": 1})
        assert a.decision == "modify"
        assert a.arguments == {"safe_arg": 1}
