"""A stalled OpenAI request must not hold a Pydantic AI run for 10 minutes.

The OpenAI client waits 600 s by default before retrying a request. In a 5-run
probe, one review call stalled for 603 s (normal calls: 17 s or less), which is
why this row ranged from 27 s to 256 s+. Every agent caps a request at
REQUEST_TIMEOUT_S, after which the OpenAI client retries it.
"""
import pytest

pytest.importorskip("pydantic_ai")

from pydantic_ai.models.test import TestModel  # noqa: E402

from runners.pydantic_ai_runner import REQUEST_TIMEOUT_S, build_agents  # noqa: E402


def test_timeout_is_well_under_openai_default_and_above_slowest_normal_call():
    assert 30 <= REQUEST_TIMEOUT_S <= 120


def test_every_agent_caps_request_time():
    for agent in build_agents(model=TestModel()):
        assert agent.model_settings == {"timeout": REQUEST_TIMEOUT_S}
