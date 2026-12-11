"""Strands Agents runner — model-driven orchestration with agents as tools.

Strands lets the model plan the work. A coordinator agent holds two specialist agents
as tools, decides when to call each one, and writes the final report. There is no
graph or handoff table: the order comes from the model, not from code.
"""
import os

from strands import Agent, tool
from strands.models.openai import OpenAIModel

from shared.metrics import RunMetrics
from shared.tools import (
    detect_aml_patterns,
    get_kyc_stats,
    get_risk_summary,
    get_sar_status,
    get_transaction_stats,
)

FRAMEWORK = "Strands Agents"


def _model() -> OpenAIModel:
    return OpenAIModel(
        client_args={"api_key": os.environ["OPENAI_API_KEY"]},
        model_id=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
    )


@tool
def tool_get_transaction_stats() -> str:
    """Get AML transaction monitoring statistics for MidwestBank."""
    return get_transaction_stats()


@tool
def tool_get_sar_status() -> str:
    """Get SAR (Suspicious Activity Report) filing status."""
    return get_sar_status()


@tool
def tool_detect_aml_patterns() -> str:
    """Detect AML red-flag patterns: structuring, layering, high-velocity."""
    return detect_aml_patterns()


@tool
def tool_get_kyc_stats() -> str:
    """Get KYC/CDD compliance statistics."""
    return get_kyc_stats()


@tool
def tool_get_risk_summary() -> str:
    """Get high-risk customer and priority risk indicators summary."""
    return get_risk_summary()


def _build_coordinator(agents_used: list[Agent]) -> Agent:
    aml_agent = Agent(
        model=_model(),
        callback_handler=None,
        tools=[tool_get_transaction_stats, tool_get_sar_status, tool_detect_aml_patterns],
        system_prompt=(
            "You are a BSA/AML compliance analyst for MidwestBank. "
            "Use your tools to retrieve transaction data, SAR filings and AML patterns, "
            "then write a concise analysis section (150-200 words). "
            "Be specific with numbers. Cite dollar amounts and percentages."
        ),
    )
    kyc_agent = Agent(
        model=_model(),
        callback_handler=None,
        tools=[tool_get_kyc_stats, tool_get_risk_summary],
        system_prompt=(
            "You are a KYC/CDD compliance specialist for MidwestBank. "
            "Use your tools to retrieve KYC statistics and risk summaries, "
            "then write a concise compliance section (150-200 words). "
            "Highlight expired KYC, PEP customers, and high-risk accounts."
        ),
    )

    @tool
    def aml_analyst(request: str) -> str:
        """Ask the AML analyst for the transaction, SAR and AML-pattern analysis."""
        return str(aml_agent(request))

    @tool
    def kyc_specialist(request: str) -> str:
        """Ask the KYC specialist for the KYC/CDD and customer-risk analysis."""
        return str(kyc_agent(request))

    coordinator = Agent(
        model=_model(),
        callback_handler=None,
        tools=[aml_analyst, kyc_specialist],
        system_prompt=(
            "You are MidwestBank's senior compliance report writer. "
            "Call aml_analyst and kyc_specialist to get their findings, then write the "
            "final FinCEN BSA/AML Compliance Report (400-500 words). Structure: "
            "Executive Summary, AML/Transaction Monitoring, SAR Filing Status, "
            "KYC/CDD, Recommended Actions. Output only the report."
        ),
    )
    agents_used.extend([coordinator, aml_agent, kyc_agent])
    return coordinator


def _record_metrics(metrics: RunMetrics, agents_used: list[Agent]) -> None:
    """One event-loop cycle is one model call. Only data tools count as tool calls."""
    coordinator, *specialists = agents_used
    metrics.llm_calls = sum(a.event_loop_metrics.cycle_count for a in agents_used)
    metrics.tool_calls = sum(
        m.call_count for a in specialists for m in a.event_loop_metrics.tool_metrics.values()
    )


def run(metrics: RunMetrics) -> str:
    print(f"\n{'='*60}")
    print(f"  Now running the pipeline using {FRAMEWORK}")
    print(f"{'='*60}")

    agents_used: list[Agent] = []
    coordinator = _build_coordinator(agents_used)
    result = coordinator(
        "Generate a complete FinCEN BSA/AML compliance report for MidwestBank Q4. "
        "Get the AML analysis and the KYC analysis first, then synthesize the report."
    )
    _record_metrics(metrics, agents_used)

    report = str(result).strip()
    print(f"\n[{FRAMEWORK}] Report generated ({len(report.split())} words)")
    print(f"\n{report[:800]}{'...' if len(report) > 800 else ''}")
    return report
