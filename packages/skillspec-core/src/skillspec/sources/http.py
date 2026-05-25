"""HttpSkillsSource — fetches a skill catalog over HTTPS.

Catalog format (JSON):

    {
      "skills": [
        {
          "name": "pdf-extract",
          "description": "Extract text from PDFs",
          "version": "1.0.0",
          "content": "# PDF Extraction\n\nUse this skill when...",
          "resources": [
            {"name": "examples", "description": "...", "url": "https://.../examples.md"}
          ],
          "scripts": []
        }
      ]
    }

Behavior:
  - GET the catalog URL on every list_skills() call (caller wraps in
    CachingSkillsSource for memoization).
  - Resources from the catalog become HttpResource instances that fetch
    on read().
  - Scripts in HTTP catalogs are NOT supported in v0 (security: arbitrary
    remote code execution). If the catalog includes scripts, log a warning
    and omit them.

Dependency: requires the `http` extra (httpx). If httpx is not installed,
__init__ raises ImportError with a helpful message.
"""

from __future__ import annotations

import logging
import warnings
from typing import Any

from skillspec.models import BlobContent, ResourceContent, Skill, SkillFrontmatter, TextContent

logger = logging.getLogger(__name__)


class HttpSkillsSource:
    """Fetches skill definitions from an HTTPS catalog endpoint."""

    def __init__(
        self,
        catalog_url: str,
        *,
        headers: dict[str, str] | None = None,
        timeout_seconds: float = 30.0,
    ) -> None:
        try:
            import httpx  # noqa: F401
        except ImportError as e:
            raise ImportError(
                "HttpSkillsSource requires httpx. Install with: pip install 'skillspec-core[http]'"
            ) from e
        self._catalog_url = catalog_url
        self._headers = headers or {}
        self._timeout = timeout_seconds

    async def list_skills(self) -> list[Skill]:
        import httpx

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.get(self._catalog_url, headers=self._headers)
            response.raise_for_status()
            data = response.json()

        skills = []
        for item in data.get("skills", []):
            if item.get("scripts"):
                warnings.warn(
                    f"HttpSkillsSource: skill {item.get('name')!r} has scripts; "
                    "remote scripts are not supported and will be omitted.",
                    stacklevel=2,
                )
            resources: list[Any] = [
                HttpResource(
                    url=r["url"],
                    name=r["name"],
                    description=r.get("description"),
                    headers=self._headers,
                    timeout_seconds=self._timeout,
                )
                for r in item.get("resources", [])
            ]
            frontmatter = SkillFrontmatter.model_validate(
                {k: v for k, v in item.items() if k not in ("content", "resources", "scripts")}
            )
            skills.append(
                Skill(
                    frontmatter=frontmatter,
                    content=item.get("content", ""),
                    resources=resources,
                    scripts=[],
                    origin=self._catalog_url,
                )
            )
        return skills


class HttpResource:
    """A Resource that fetches its content from an HTTP(S) URL on read()."""

    def __init__(
        self,
        url: str,
        name: str,
        description: str | None = None,
        *,
        headers: dict[str, str] | None = None,
        timeout_seconds: float = 30.0,
    ) -> None:
        self.name = name
        self.description = description
        self._url = url
        self._headers = headers or {}
        self._timeout = timeout_seconds

    async def read(self) -> ResourceContent:
        import httpx

        async with httpx.AsyncClient(timeout=self._timeout) as client:
            response = await client.get(self._url, headers=self._headers)
            response.raise_for_status()

        content_type = response.headers.get("content-type", "")
        mime = content_type.split(";")[0].strip() or None
        if mime is None or mime.startswith("text/") or mime == "application/json":
            return TextContent(text=response.text, mime_type=mime or "text/plain")
        return BlobContent(data=response.content, mime_type=mime)
