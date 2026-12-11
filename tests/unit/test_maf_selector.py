"""The MAF runner replaces AutoGen's RoundRobinGroupChat with a selection function.

That function is the whole orchestration policy, so it is tested directly: a fixed
speaking order, one turn each, no LLM needed.
"""
from __future__ import annotations

from collections import OrderedDict

import pytest

pytest.importorskip("agent_framework_orchestrations")

from agent_framework.orchestrations import GroupChatState  # noqa: E402

from runners.maf_runner import SPEAKING_ORDER, round_robin  # noqa: E402


def _state(round_no: int) -> GroupChatState:
    return GroupChatState(
        current_round=round_no,
        participants=OrderedDict((n, "") for n in SPEAKING_ORDER),
        conversation=[],
    )


def test_speaking_order_is_analyst_then_compliance_then_writer():
    assert SPEAKING_ORDER == ["Data_Analyst", "Compliance_Analyst", "Report_Writer"]


@pytest.mark.parametrize("round_no", [0, 1, 2])
def test_each_agent_speaks_in_its_own_round(round_no):
    assert round_robin(_state(round_no)) == SPEAKING_ORDER[round_no]


def test_order_wraps_like_autogen_round_robin():
    assert round_robin(_state(3)) == "Data_Analyst"


def test_final_report_is_the_writers_message_not_the_orchestrators():
    """Regression: the first live run returned 0 words. The workflow output holds
    AgentResponse objects, and the orchestrator's closing note comes last."""
    from agent_framework import AgentResponse, Message

    from runners.maf_runner import _final_report

    outputs = [
        AgentResponse(messages=[Message("assistant", ["# Report\nbody"], author_name="Report_Writer")]),
        AgentResponse(messages=[Message("assistant", ["max rounds reached"], author_name="group_chat_orchestrator")]),
    ]
    assert _final_report(outputs) == "# Report\nbody"
