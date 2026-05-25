"""Decorator sources — cross-cutting behavior layered on top of any SkillsSource.

The decorator pattern keeps the provider thin: every cross-cutting concern
(filtering, caching, dedupe, approval, audit) is a SkillsSource that wraps
another SkillsSource and intercepts list_skills().

For decorators that need to intercept resource reads or script execution
(Approval, Audit), the implementation strategy is to WRAP the Resource and
Script objects on each Skill returned from list_skills, not to override
provider methods. This keeps the provider trivial.
"""

from __future__ import annotations

import time
from collections.abc import Awaitable, Callable
from typing import Any, cast

import structlog

from skillspec.errors import ApprovalDeniedError
from skillspec.models import Approval, ResourceContent, Skill
from skillspec.protocols import SkillsSource

logger = structlog.get_logger("skillspec.dedupe")


class DelegatingSkillsSource:
    """Base class for decorator sources. Holds a reference to the inner source."""

    def __init__(self, inner: SkillsSource) -> None:
        self._inner = inner

    async def list_skills(self) -> list[Skill]:
        return await self._inner.list_skills()


class AggregatingSkillsSource:
    """Merges results from multiple sources into a single skill list.

    Order is preserved (first source's skills come first). Does NOT
    deduplicate — wrap in DeduplicatingSkillsSource for that.
    """

    def __init__(self, sources: list[SkillsSource]) -> None:
        self._sources = list(sources)

    async def list_skills(self) -> list[Skill]:
        result: list[Skill] = []
        for source in self._sources:
            result.extend(await source.list_skills())
        return result


class FilteringSkillsSource(DelegatingSkillsSource):
    """Applies a predicate; only skills returning True are forwarded."""

    def __init__(self, inner: SkillsSource, predicate: Callable[[Skill], bool]) -> None:
        super().__init__(inner)
        self._predicate = predicate

    async def list_skills(self) -> list[Skill]:
        skills = await self._inner.list_skills()
        return [s for s in skills if self._predicate(s)]


class CachingSkillsSource(DelegatingSkillsSource):
    """Caches the result of list_skills.

    Two modes:
      - ttl_seconds=None: load once, never refresh.
      - ttl_seconds=N:    refresh after N seconds.
    """

    def __init__(self, inner: SkillsSource, ttl_seconds: float | None = None) -> None:
        super().__init__(inner)
        self._ttl = ttl_seconds
        self._cache: list[Skill] | None = None
        self._loaded_at: float = 0.0

    async def list_skills(self) -> list[Skill]:
        now = time.monotonic()
        if self._cache is None or (self._ttl is not None and now - self._loaded_at >= self._ttl):
            self._cache = await self._inner.list_skills()
            self._loaded_at = now
        return list(self._cache)


class DeduplicatingSkillsSource(DelegatingSkillsSource):
    """Removes duplicate skills by name, first-wins (case-insensitive)."""

    def __init__(self, inner: SkillsSource) -> None:
        super().__init__(inner)

    async def list_skills(self) -> list[Skill]:
        skills = await self._inner.list_skills()
        seen: dict[str, str] = {}
        result: list[Skill] = []
        for skill in skills:
            key = skill.frontmatter.name.lower()
            if key in seen:
                logger.warning(
                    "skillspec.dedupe",
                    skill_name=skill.frontmatter.name,
                    kept_origin=seen[key],
                    skipped_origin=skill.origin,
                )
            else:
                seen[key] = skill.origin
                result.append(skill)
        return result


ApprovalCallback = Callable[[Skill, Any, dict[str, Any]], Awaitable[Approval]]
"""Type alias: (skill, script, arguments) -> Approval. Always async."""


class _ApprovalGatedScript:
    """Wraps a Script to gate execution through an approval callback."""

    def __init__(self, script: Any, skill: Skill, callback: ApprovalCallback) -> None:
        self.name = script.name
        self.description = script.description
        self.parameters_schema = script.parameters_schema
        self._script = script
        self._skill = skill
        self._callback = callback

    async def run(self, skill: Skill, arguments: dict[str, Any]) -> Any:
        approval = await self._callback(skill, self._script, arguments)
        if approval.decision == "deny":
            raise ApprovalDeniedError(skill.frontmatter.name, self._script.name, approval.reason)
        if approval.decision == "modify":
            arguments = approval.arguments or {}
        return await self._script.run(skill, arguments)


class ApprovalSkillsSource(DelegatingSkillsSource):
    """Gates script execution on an approval callback."""

    def __init__(self, inner: SkillsSource, callback: ApprovalCallback) -> None:
        super().__init__(inner)
        self._callback = callback

    async def list_skills(self) -> list[Skill]:
        skills = await self._inner.list_skills()
        result = []
        for skill in skills:
            wrapped_scripts = [
                _ApprovalGatedScript(s, skill, self._callback) for s in skill.scripts
            ]
            result.append(skill.model_copy(update={"scripts": wrapped_scripts}))
        return result


AuditEmitter = Callable[[str, dict[str, Any]], None]
"""Type alias: (event_name, fields) -> None. Sync; should not block."""


class _AuditedScript:
    """Wraps a Script to emit audit events on run."""

    def __init__(self, script: Any, skill: Skill, emitter: AuditEmitter) -> None:
        self.name = script.name
        self.description = script.description
        self.parameters_schema = script.parameters_schema
        self._script = script
        self._skill = skill
        self._emitter = emitter

    async def run(self, skill: Skill, arguments: dict[str, Any]) -> Any:
        try:
            result = await self._script.run(skill, arguments)
            self._emitter(
                "skillspec.script.run",
                {
                    "skill_name": skill.frontmatter.name,
                    "script_name": self._script.name,
                    "ok": True,
                },
            )
            return result
        except Exception:
            self._emitter(
                "skillspec.script.run",
                {
                    "skill_name": skill.frontmatter.name,
                    "script_name": self._script.name,
                    "ok": False,
                },
            )
            raise


class _AuditedResource:
    """Wraps a Resource to emit audit events on read."""

    def __init__(self, resource: Any, skill: Skill, emitter: AuditEmitter) -> None:
        self.name = resource.name
        self.description = resource.description
        self._resource = resource
        self._skill = skill
        self._emitter = emitter

    async def read(self) -> ResourceContent:
        try:
            result = await self._resource.read()
            self._emitter(
                "skillspec.resource.read",
                {
                    "skill_name": self._skill.frontmatter.name,
                    "resource_name": self._resource.name,
                    "ok": True,
                },
            )
            return cast(ResourceContent, result)
        except Exception:
            self._emitter(
                "skillspec.resource.read",
                {
                    "skill_name": self._skill.frontmatter.name,
                    "resource_name": self._resource.name,
                    "ok": False,
                },
            )
            raise


class AuditingSkillsSource(DelegatingSkillsSource):
    """Emits structured events for every observable operation."""

    def __init__(self, inner: SkillsSource, emitter: AuditEmitter) -> None:
        super().__init__(inner)
        self._emitter = emitter

    async def list_skills(self) -> list[Skill]:
        skills = await self._inner.list_skills()
        self._emitter("skillspec.list_skills", {"count": len(skills)})
        result = []
        for skill in skills:
            wrapped_resources = [_AuditedResource(r, skill, self._emitter) for r in skill.resources]
            wrapped_scripts = [_AuditedScript(s, skill, self._emitter) for s in skill.scripts]
            result.append(
                skill.model_copy(
                    update={"resources": wrapped_resources, "scripts": wrapped_scripts}
                )
            )
        return result
