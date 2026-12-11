"""Google ADK must return the synthesized report, not the quality critic's note."""
import pytest

pytest.importorskip("google.adk")

from runners.google_adk_runner import _final_report  # noqa: E402


def test_returns_synthesized_report_from_session_state():
    state = {
        "final_report": "# MidwestBank report with 455 words",
        "critic_feedback": "All criteria pass.",
    }
    assert _final_report(state) == "# MidwestBank report with 455 words"


def test_missing_report_returns_empty_string():
    assert _final_report({"critic_feedback": "failed"}) == ""
