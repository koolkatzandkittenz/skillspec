"""SkillsProviderBuilder — fluent assembly of provider + composed sources.

Implementation order on build():
    1. Collect sources, wrap in AggregatingSkillsSource.
    2. Apply DeduplicatingSkillsSource if with_deduplication was called.
    3. Apply FilteringSkillsSource if with_filter was called.
    4. Apply ApprovalSkillsSource if with_approval was called.
    5. Apply AuditingSkillsSource if with_audit was called.
    6. Apply CachingSkillsSource if with_cache was called (outermost).
    7. Wrap in SkillsProvider and return.

The order (dedupe -> filter -> approval -> audit -> cache) is intentional
and tested. Do not reorder.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Self

from skillspec.models import Skill
from skillspec.protocols import ScriptRunner, SkillsSource

if TYPE_CHECKING:
    from skillspec.provider import SkillsProvider
    from skillspec.sources.decorators import ApprovalCallback, AuditEmitter

_SENTINEL = object()


class SkillsProviderBuilder:
    """Fluent builder for SkillsProvider."""

    def __init__(self) -> None:
        self._sources: list[SkillsSource] = []
        self._filter: Callable[[Skill], bool] | None = None
        self._ttl: float | None | object = _SENTINEL
        self._dedupe: bool = False
        self._approval: ApprovalCallback | None = None
        self._audit: AuditEmitter | None = None

    def add_file_source(
        self,
        path: str | Path,
        script_runner: ScriptRunner | None = None,
    ) -> Self:
        from skillspec.sources.file import FileSkillsSource

        self._sources.append(FileSkillsSource([path], script_runner=script_runner))
        return self

    def add_inline_skills(self, *skills: Skill) -> Self:
        from skillspec.sources.inline import InMemorySkillsSource

        self._sources.append(InMemorySkillsSource(list(skills)))
        return self

    def add_http_source(self, catalog_url: str) -> Self:
        from skillspec.sources.http import HttpSkillsSource

        self._sources.append(HttpSkillsSource(catalog_url))
        return self

    def add_source(self, source: SkillsSource) -> Self:
        self._sources.append(source)
        return self

    def with_filter(self, predicate: Callable[[Skill], bool]) -> Self:
        self._filter = predicate
        return self

    def with_cache(self, ttl_seconds: float | None = None) -> Self:
        self._ttl = ttl_seconds
        return self

    def with_deduplication(self) -> Self:
        self._dedupe = True
        return self

    def with_approval(self, callback: ApprovalCallback) -> Self:
        self._approval = callback
        return self

    def with_audit(self, emitter: AuditEmitter) -> Self:
        self._audit = emitter
        return self

    def build(self) -> SkillsProvider:
        from skillspec.provider import SkillsProvider
        from skillspec.sources.decorators import (
            AggregatingSkillsSource,
            ApprovalSkillsSource,
            AuditingSkillsSource,
            CachingSkillsSource,
            DeduplicatingSkillsSource,
            FilteringSkillsSource,
        )

        source: SkillsSource = AggregatingSkillsSource(self._sources)

        if self._dedupe:
            source = DeduplicatingSkillsSource(source)
        if self._filter is not None:
            source = FilteringSkillsSource(source, self._filter)
        if self._approval is not None:
            source = ApprovalSkillsSource(source, self._approval)
        if self._audit is not None:
            source = AuditingSkillsSource(source, self._audit)
        if self._ttl is not _SENTINEL:
            source = CachingSkillsSource(source, self._ttl)  # type: ignore[arg-type]

        return SkillsProvider(source)
