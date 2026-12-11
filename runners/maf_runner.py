"""Microsoft Agent Framework runner — round-robin group chat orchestration.

MAF is the successor to AutoGen (AutoGen is in maintenance mode). This runner keeps
AutoGen's shape, three agents taking fixed turns in a group chat, so the benchmark
row stays comparable. Two things change because MAF supports them natively:

- The analysts call the shared tools themselves instead of receiving pre-fetched data.
- Middleware counts every model call and tool call, so the metrics are measured.
"""
import asyncio
import os

from agent_framework import Agent, AgentResponse, Message, chat_middleware, function_middleware
from agent_framework.openai import OpenAIChatClient
from agent_framework.orchestrations import GroupChatBuilder, GroupChatState

from shared.metrics import RunMetrics
from shared.tools import (
    detect_aml_patterns,
    get_kyc_stats,
    get_risk_summary,
    get_sar_status,
    get_transaction_stats,
)

FRAMEWORK = "Microsoft Agent Framework"
SPEAKING_ORDER = ["Data_Analyst", "Compliance_Analyst", "Report_Writer"]


def round_robin(state: GroupChatState) -> str:
    """Fixed turn order, the MAF equivalent of AutoGen's RoundRobinGroupChat."""
    return SPEAKING_ORDER[state.current_round % len(SPEAKING_ORDER)]


def _build_workflow(metrics: RunMetrics):
    @chat_middleware
    async def count_llm_calls(context, call_next):
        metrics.llm_calls += 1
        await call_next()

    @function_middleware
    async def count_tool_calls(context, call_next):
        metrics.tool_calls += 1
        await call_next()

    client = OpenAIChatClient(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        api_key=os.environ["OPENAI_API_KEY"],
    )
    middleware = [count_llm_calls, count_tool_calls]

    data_analyst = Agent(
        client=client,
        name="Data_Analyst",
        middleware=middleware,
        tools=[get_transaction_stats, get_sar_status, detect_aml_patterns],
        instructions=(
            "You are MidwestBank's BSA/AML data analyst. Call your tools to get the "
            "transaction, SAR and AML pattern data. Then give a data-driven summary of "
            "the key findings: suspicious transaction counts, SAR filing backlog and "
            "AML patterns detected. Be specific with numbers. 3-5 bullet points."
        ),
    )

    compliance_analyst = Agent(
        client=client,
        name="Compliance_Analyst",
        middleware=middleware,
        tools=[get_kyc_stats, get_risk_summary],
        instructions=(
            "You are MidwestBank's compliance risk analyst. Call your tools to get the "
            "KYC and risk data. Then assess the regulatory risk: which findings require "
            "immediate SAR filing, which KYC gaps pose BSA violations, and what enhanced "
            "due diligence is needed for high-risk/PEP customers. Provide risk severity "
            "ratings. 3-5 bullet points."
        ),
    )

    report_writer = Agent(
        client=client,
        name="Report_Writer",
        middleware=middleware,
        instructions=(
            "You are MidwestBank's senior compliance report writer. "
            "Read the Data Analyst and Compliance Analyst, then produce "
            "the final FinCEN BSA/AML Compliance Report. Structure:\n"
            "# MidwestBank — FinCEN BSA/AML Compliance Report Q4\n"
            "## Executive Summary\n"
            "## Transaction Monitoring Findings\n"
            "## SAR Filing Status\n"
            "## KYC/CDD Compliance\n"
            "## AML Pattern Analysis\n"
            "## Recommended Actions\n"
            "400-500 words."
        ),
    )

    return GroupChatBuilder(
        participants=[data_analyst, compliance_analyst, report_writer],
        selection_func=round_robin,
        max_rounds=len(SPEAKING_ORDER),
        output_from=[report_writer],
    ).build()


def _final_report(outputs: list) -> str:
    """Return the Report_Writer's last message from the workflow output.

    The output holds AgentResponse objects (one per surfaced participant), and the
    orchestrator's own "max rounds reached" note is always last, so filter by author.
    """
    messages: list = []
    for out in outputs:
        if isinstance(out, AgentResponse):
            messages.extend(out.messages)
        else:
            messages.extend(out if isinstance(out, list) else [out])
    for msg in reversed(messages):
        if isinstance(msg, Message) and msg.author_name == "Report_Writer" and msg.text:
            return msg.text.strip()
    return ""


async def _run_async(metrics: RunMetrics) -> str:
    workflow = _build_workflow(metrics)
    task = (
        "Generate a complete FinCEN BSA/AML compliance report for MidwestBank Q4. "
        "Data Analyst: provide key data findings. "
        "Compliance Analyst: assess regulatory risks and obligations. "
        "Report Writer: synthesize into the final structured report."
    )
    result = await workflow.run(task)
    return _final_report(result.get_outputs())


def run(metrics: RunMetrics) -> str:
    print(f"\n{'='*60}")
    print(f"  Now running the pipeline using {FRAMEWORK}")
    print(f"{'='*60}")

    report = asyncio.run(_run_async(metrics))
    print(f"\n[{FRAMEWORK}] Report generated ({len(report.split())} words)")
    print(f"\n{report[:800]}{'...' if len(report) > 800 else ''}")
    return report
