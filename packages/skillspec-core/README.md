# skillspec-core

Models, sources, provider, and builder for skillspec — the framework-agnostic
[Agent Skills](https://agentskills.io) runtime.

## Install

```bash
pip install skillspec-core
pip install "skillspec-core[http]"    # adds HttpSkillsSource via httpx
```

## Quick start

```python
import asyncio
from skillspec.builder import SkillsProviderBuilder

async def main() -> None:
    provider = (
        SkillsProviderBuilder()
        .add_file_source("./skills")
        .build()
    )

    # List available skills
    for s in await provider.list_skills():
        print(s.name, "—", s.description)

    # Load a skill's full instructions
    skill = await provider.load_skill("pdf-extract")
    print(skill.content)

asyncio.run(main())
```

## Sources

| Class                         | Description                                          |
| ----------------------------- | ---------------------------------------------------- |
| `FileSkillsSource`            | Discovers `SKILL.md` directories on disk             |
| `InMemorySkillsSource`        | Holds skills constructed in code                     |
| `HttpSkillsSource`            | Fetches a JSON skill catalog from a URL              |
| `AggregatingSkillsSource`     | Merges multiple sources into one                     |
| `FilteringSkillsSource`       | Predicate-based inclusion/exclusion                  |
| `CachingSkillsSource`         | TTL or load-once in-memory cache                     |
| `DeduplicatingSkillsSource`   | First-wins deduplication by name                     |
| `ApprovalSkillsSource`        | Gates script execution on a human-approval callback  |
| `AuditingSkillsSource`        | Emits structured events for every operation          |

All decorator sources implement `SkillsSource` and wrap another source.
Compose them directly or use `SkillsProviderBuilder`.

## Programmatic skills

```python
from skillspec.sources.inline import InMemorySkillsSource, InlineScript
from skillspec.models import Skill, SkillFrontmatter

async def greet(name: str) -> str:
    return f"Hello, {name}!"

skill = Skill(
    frontmatter=SkillFrontmatter(name="greet", description="Greets a user."),
    content="# Greet\n\nSay hello.",
    scripts=[InlineScript(name="run", handler=greet)],
    origin="inline:greet",
)

provider = SkillsProviderBuilder().add_inline_skills(skill).build()
```

## File layout

A file-based skill is a directory containing `SKILL.md`:

```
skills/
└── pdf-extract/
    ├── SKILL.md           # frontmatter + instructions
    ├── references/        # supplementary text resources
    ├── assets/            # binary assets (images, PDFs, etc.)
    └── scripts/           # executable scripts
        └── extract.py
```

`SKILL.md` frontmatter:

```yaml
---
name: pdf-extract
description: Extract text from PDF files.
version: 1.0.0
---
```
