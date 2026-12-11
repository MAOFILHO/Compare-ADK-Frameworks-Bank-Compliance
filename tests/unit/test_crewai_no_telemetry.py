"""CrewAI must never send anonymous usage telemetry to crew.ai, whatever .env says."""
import importlib

import pytest

pytest.importorskip("crewai")


def test_runner_turns_crewai_telemetry_off(monkeypatch):
    monkeypatch.setenv("CREWAI_DISABLE_TELEMETRY", "false")
    from runners import crewai_runner

    importlib.reload(crewai_runner)

    from crewai.telemetry.telemetry import Telemetry

    assert Telemetry()._should_execute_telemetry() is False
