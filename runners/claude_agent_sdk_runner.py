"""Claude Agent SDK runner — lead agent delegating to subagents.

The Claude Agent SDK runs the Claude Code agent loop. The shared tools are served
from an in-process MCP server. A lead agent delegates to two subagents through the
built-in Agent tool, then writes the report. Every other built-in tool (files, shell,
web) is switched off, so the run touches only the compliance data.

This is the only runner on a non-OpenAI model. It needs ANTHROPIC_API_KEY and uses
CLAUDE_MODEL (default: the Haiku tier, the closest match to gpt-4o-mini on cost).
"""
import asyncio
import os

from claude_agent_sdk import (
    AgentDefinition,
    ClaudeAgentOptions,
    ResultMessage,
    create_sdk_mcp_server,
    query,
    tool,
)

from shared.metrics import RunMetrics
from shared.tools import (
    detect_aml_patterns,
    get_kyc_stats,
    get_risk_summary,
    get_sar_status,
    get_transaction_stats,
)

FRAMEWORK = "Claude Agent SDK"
MODEL = os.getenv("CLAUDE_MODEL", "claude-haiku-5-5")
SERVER = "compliance"
MAX_BUDGET_USD = 1.0

_SHARED = {
    "get_transaction_stats": (get_transaction_stats, "Get AML transaction monitoring statistics for MidwestBank."),
    "get_sar_status": (get_sar_status, "Get SAR (Suspicious Activity Report) filing status."),
    "detect_aml_patterns": (detect_aml_patterns, "Detect AML red-flag patterns: structuring, layering, high-velocity."),
    "get_kyc_stats": (get_kyc_stats, "Get KYC/CDD compliance statistics."),
    "get_risk_summary": (get_risk_summary, "Get high-risk customer and priority risk indicators summary."),
}


def _mcp(name: str) -> str:
    return f"mcp__{SERVER}__{name}"


def _build_server(metrics: RunMetrics):
    def make(name: str):
        fn, description = _SHARED[name]

        @tool(name, description, {})
        async def handler(args):
            metrics.tool_calls += 1
            return {"content": [{"type": "text", "text": fn()}]}

        return handler

    return create_sdk_mcp_server(name=SERVER, tools=[make(n) for n in _SHARED])


def _options(metrics: RunMetrics) -> ClaudeAgentOptions:
    aml_tools = [_mcp(n) for n in ("get_transaction_stats", "get_sar_status", "detect_aml_patterns")]
    kyc_tools = [_mcp(n) for n in ("get_kyc_stats", "get_risk_summary")]
    return ClaudeAgentOptions(
        model=MODEL,
        system_prompt=(
            "You are MidwestBank's senior compliance report writer. Delegate to the "
            "aml-analyst and kyc-specialist subagents to get their findings, then write "
            "the final FinCEN BSA/AML Compliance Report (400-500 words). Structure: "
            "Executive Summary, AML/Transaction Monitoring, SAR Filing Status, KYC/CDD, "
            "Recommended Actions. Output only the report."
        ),
        mcp_servers={SERVER: _build_server(metrics)},
        tools=["Agent"],
        allowed_tools=["Agent", *aml_tools, *kyc_tools],
        permission_mode="dontAsk",
        setting_sources=[],
        max_budget_usd=MAX_BUDGET_USD,
        agents={
            "aml-analyst": AgentDefinition(
                description="BSA/AML analyst. Use for transaction, SAR and AML-pattern analysis.",
                prompt=(
                    "You are a BSA/AML compliance analyst for MidwestBank. Use your tools to "
                    "retrieve transaction data, SAR filings and AML patterns, then write a "
                    "concise analysis section (150-200 words). Be specific with numbers."
                ),
                tools=aml_tools,
                model="inherit",
            ),
            "kyc-specialist": AgentDefinition(
                description="KYC/CDD specialist. Use for KYC status, PEP and customer-risk analysis.",
                prompt=(
                    "You are a KYC/CDD compliance specialist for MidwestBank. Use your tools "
                    "to retrieve KYC statistics and risk summaries, then write a concise "
                    "section (150-200 words). Highlight expired KYC, PEP customers, and "
                    "high-risk accounts."
                ),
                tools=kyc_tools,
                model="inherit",
            ),
        },
    )


async def _run_async(metrics: RunMetrics) -> str:
    report = ""
    async for message in query(
        prompt=(
            "Generate a complete FinCEN BSA/AML compliance report for MidwestBank Q4. "
            "Get the AML analysis and the KYC analysis first, then synthesize the report."
        ),
        options=_options(metrics),
    ):
        if isinstance(message, ResultMessage):
            # num_turns counts the lead agent's model turns; subagent turns are not included.
            metrics.llm_calls = message.num_turns
            if message.is_error:
                raise RuntimeError(f"Claude Agent SDK run failed: {message.subtype} {message.errors}")
            report = (message.result or "").strip()
    return report


def run(metrics: RunMetrics) -> str:
    print(f"\n{'='*60}")
    print(f"  Now running the pipeline using {FRAMEWORK}")
    print(f"{'='*60}")

    if not os.getenv("ANTHROPIC_API_KEY"):
        # Without a key the bundled CLI would fall back to a local Claude login,
        # which bills a personal plan and makes the benchmark non-reproducible.
        raise RuntimeError("ANTHROPIC_API_KEY not set. Add it to .env to run the Claude Agent SDK.")

    report = asyncio.run(_run_async(metrics))
    print(f"\n[{FRAMEWORK}] Report generated ({len(report.split())} words)")
    print(f"\n{report[:800]}{'...' if len(report) > 800 else ''}")
    return report
