"""CrewAI must never upload traces to crew.ai, whatever CREWAI_TRACING_ENABLED says.

A `.env` with CREWAI_TRACING_ENABLED=true turned on CrewAI's ephemeral trace
upload, which sends the compliance report to app.crewai.com and prints a
public access link. The runner pins tracing off on the Crew itself.
"""
import pytest

pytest.importorskip("crewai")

from runners import crewai_runner  # noqa: E402
from shared.metrics import RunMetrics  # noqa: E402


class _FakeCrew:
    kwargs: dict = {}

    def __init__(self, **kwargs):
        _FakeCrew.kwargs = kwargs

    def kickoff(self):
        return "report"


def test_crew_is_built_with_tracing_off(monkeypatch):
    monkeypatch.setenv("CREWAI_TRACING_ENABLED", "true")
    monkeypatch.setattr(crewai_runner, "Crew", _FakeCrew)

    crewai_runner.run(RunMetrics(framework=crewai_runner.FRAMEWORK))

    assert _FakeCrew.kwargs.get("tracing") is False
