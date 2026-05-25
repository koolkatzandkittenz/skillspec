"""Tests for ModalRunner.

Modal tests require a configured Modal account and run actual cloud
workloads. Default test run only verifies the API contract.
"""

from __future__ import annotations

import pytest

modal = pytest.importorskip("modal")

from skillspec_runners import ModalRunner, ModalRunnerConfig  # noqa: E402


class TestConfigDefaults:
    def test_strategy_default(self) -> None:
        cfg = ModalRunnerConfig()
        assert cfg.strategy == "ephemeral"

    def test_frozen(self) -> None:
        cfg = ModalRunnerConfig()
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            cfg.strategy = "shared"  # type: ignore[misc]

    def test_strategy_must_be_known(self) -> None:
        from pydantic import ValidationError

        with pytest.raises(ValidationError):
            ModalRunnerConfig(strategy="bogus")  # type: ignore[arg-type]


class TestConstruction:
    def test_default_config(self) -> None:
        runner = ModalRunner()
        assert runner is not None


# End-to-end Modal tests would be marked @pytest.mark.modal and require
# `modal token set` to have been run. They belong in a separate integration suite.
