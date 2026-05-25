"""Conformance tests: end-to-end script execution.

Wires SubprocessRunner into a real FileSkillsSource pointing at the
valid_skill fixture and exercises stage 3b across the stack.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from skillspec.builder import SkillsProviderBuilder
from skillspec_runners import SubprocessRunner

FIXTURES = Path(__file__).parent / "fixtures"

pytestmark = pytest.mark.conformance


@pytest.fixture
def provider_with_runner():
    return (
        SkillsProviderBuilder().add_file_source(FIXTURES, script_runner=SubprocessRunner()).build()
    )


class TestScriptExecution:
    async def test_runs_compute_script(self, provider_with_runner) -> None:
        result = await provider_with_runner.run_script("valid-skill", "compute", {"value": 21})
        assert result == {"doubled": 42}

    async def test_script_receives_arguments(self, provider_with_runner) -> None:
        result = await provider_with_runner.run_script("valid-skill", "compute", {"value": 7})
        assert result["doubled"] == 14
