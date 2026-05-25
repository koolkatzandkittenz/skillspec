"""skillspec — framework-agnostic Agent Skills runtime.

Public API. Sub-modules are implementation detail; import from this module.
"""

from skillspec.builder import SkillsProviderBuilder
from skillspec.errors import (
    ApprovalDeniedError,
    ResourceNotFoundError,
    ScriptExecutionError,
    SkillNotFoundError,
    SkillValidationError,
)
from skillspec.models import (
    Approval,
    BlobContent,
    ResourceContent,
    Skill,
    SkillFrontmatter,
    SkillSummary,
    TextContent,
)
from skillspec.protocols import (
    Resource,
    Script,
    ScriptRunner,
    SkillsSource,
)
from skillspec.provider import SkillsProvider
from skillspec.sources.decorators import (
    AggregatingSkillsSource,
    ApprovalSkillsSource,
    AuditingSkillsSource,
    CachingSkillsSource,
    DeduplicatingSkillsSource,
    DelegatingSkillsSource,
    FilteringSkillsSource,
)
from skillspec.sources.file import FileSkillsSource
from skillspec.sources.http import HttpSkillsSource
from skillspec.sources.inline import InlineResource, InlineScript, InMemorySkillsSource

__version__ = "0.0.1"

__all__ = [
    "AggregatingSkillsSource",
    "Approval",
    "ApprovalDeniedError",
    "ApprovalSkillsSource",
    "AuditingSkillsSource",
    "BlobContent",
    "CachingSkillsSource",
    "DeduplicatingSkillsSource",
    "DelegatingSkillsSource",
    "FileSkillsSource",
    "FilteringSkillsSource",
    "HttpSkillsSource",
    "InMemorySkillsSource",
    "InlineResource",
    "InlineScript",
    "Resource",
    "ResourceContent",
    "ResourceNotFoundError",
    "Script",
    "ScriptExecutionError",
    "ScriptRunner",
    "Skill",
    "SkillFrontmatter",
    "SkillNotFoundError",
    "SkillSummary",
    "SkillValidationError",
    "SkillsProvider",
    "SkillsProviderBuilder",
    "SkillsSource",
    "TextContent",
    "__version__",
]
