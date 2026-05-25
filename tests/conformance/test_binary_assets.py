"""Conformance tests: binary asset handling.

The discriminated ResourceContent union is the load-bearing decision
from spec v0.2.0. These tests validate it across the stack.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from skillspec.builder import SkillsProviderBuilder
from skillspec.models import BlobContent, TextContent

FIXTURES = Path(__file__).parent / "fixtures"

pytestmark = pytest.mark.conformance


@pytest.fixture
def provider():
    return SkillsProviderBuilder().add_file_source(FIXTURES).build()


class TestResourceContentDiscrimination:
    async def test_text_resource_is_text_content(self, provider) -> None:
        content = await provider.read_resource("binary_skill", "notes")
        assert isinstance(content, TextContent)
        assert "Plain text" in content.text

    async def test_png_is_blob_content(self, provider) -> None:
        content = await provider.read_resource("binary_skill", "image")
        assert isinstance(content, BlobContent)
        assert content.mime_type == "image/png"

    async def test_pdf_is_blob_content(self, provider) -> None:
        content = await provider.read_resource("binary_skill", "doc")
        assert isinstance(content, BlobContent)
        assert content.mime_type == "application/pdf"

    async def test_blob_data_preserved_byte_for_byte(self, provider) -> None:
        content = await provider.read_resource("binary_skill", "image")
        assert isinstance(content, BlobContent)
        expected = (FIXTURES / "binary_skill" / "assets" / "image.png").read_bytes()
        assert content.data == expected
