"""Generate the final ADK comparison report and metrics table."""
import os

from shared.metrics import RunMetrics

ADK_DESCRIPTIONS = {
    "LangGraph": {
        "orchestration": "Graph (nodes + edges, fan-out with Send)",
        "control": "Maximum — every path explicit",
        "state": "Explicit TypedDict (ComplianceState)",
        "strengths": "Deterministic routing, HITL interrupt, MemorySaver checkpoints",
        "best_for": "Complex enterprise workflows, compliance, auditable paths",
    },
    "OpenAI Agent SDK": {
        "orchestration": "Handoff-based (triage → specialist agents)",
        "control": "Medium — LLM decides when to hand off",
        "state": "Implicit conversation history",
        "strengths": "Built-in guardrails, SQLiteSession memory, OpenAI tracing dashboard",
        "best_for": "OpenAI-native apps, voice (RealtimeAgent), fast iteration",
    },
    "CrewAI": {
        "orchestration": "Role-based sequential (Researcher → Analyst → Writer)",
        "control": "Medium — process type (sequential/hierarchical) decides order",
        "state": "Task context chain (output flows to next task)",
        "strengths": "Natural role/goal/backstory pattern, good for creative/content workflows",
        "best_for": "Content pipelines, research teams, editorial workflows",
    },
    "Microsoft Agent Framework": {
        "orchestration": "Group chat — round-robin selection function (fixed turn order)",
        "control": "Medium — code picks the speaker, agents decide their own tool calls",
        "state": "Shared group-chat conversation, checkpointable workflow state",
        "strengths": "AutoGen successor, Sequential/Concurrent/Handoff/GroupChat/Magentic builders, middleware, Azure AI Foundry native",
        "best_for": "Azure and .NET/Python shops, multi-agent debate, long-running workflows",
    },
    "Google ADK": {
        "orchestration": "Structured: ParallelAgent → SequentialAgent → LoopAgent",
        "control": "High — pipeline structure is explicit, loop has max_iterations",
        "state": "Session state (key/value via output_key)",
        "strengths": "Native GCP integration, built-in quality review loop, LiteLLM flexibility",
        "best_for": "Google Cloud workloads, Gemini models, structured pipelines with retry",
    },
    "Pydantic AI": {
        "orchestration": "Typed agents inside a pydantic-graph state machine (map/join/decision)",
        "control": "High — explicit nodes/edges plus type-enforced agent contracts",
        "state": "Typed dataclass graph state (ComplianceState) + DI via RunContext",
        "strengths": "Pydantic-validated structured output, dependency injection, model-agnostic, Mermaid diagrams, TestModel for LLM-free tests",
        "best_for": "Type-safe production pipelines, teams already using Pydantic/FastAPI",
    },
    "Strands Agents": {
        "orchestration": "Model-driven — coordinator agent calls specialist agents as tools",
        "control": "Low — the model plans the order, code only supplies tools",
        "state": "Per-agent conversation history",
        "strengths": "Very little code, any model provider, AWS Bedrock/AgentCore native, OpenTelemetry metrics",
        "best_for": "AWS workloads, quick agents where the model can plan the steps",
    },
    "Claude Agent SDK": {
        "orchestration": "Lead agent delegates to subagents via the built-in Agent tool",
        "control": "Low-medium — model delegates, options fence tools, permissions and budget",
        "state": "Session transcript per agent, resumable sessions",
        "strengths": "Claude Code agent loop, in-process MCP tools, subagents, permission modes, hard USD budget cap",
        "best_for": "Claude-based agents that need tool permissions, MCP and long autonomous runs",
    },
}


def print_comparison(results: list[tuple[RunMetrics, str]]) -> None:
    print("\n")
    print("=" * 70)
    print("  ADK FRAMEWORKS COMPARISON — MIDWESTBANK COMPLIANCE PIPELINE")
    print("=" * 70)

    print(f"\n{'Framework':<27} {'Status':<10} {'Time(s)':<10} {'LLM Calls':<12} {'Report Words':<14}")
    print("-" * 70)
    for m, _ in results:
        print(f"{m.framework:<27} {m.status:<10} {m.elapsed_seconds:<10} {m.llm_calls:<12} {m.report_word_count:<14}")

    print("\n")
    print("=" * 70)
    print("  ARCHITECTURAL COMPARISON")
    print("=" * 70)

    for m, _ in results:
        desc = ADK_DESCRIPTIONS.get(m.framework, {})
        print(f"\n  [{m.framework}]")
        print(f"    Orchestration : {desc.get('orchestration', 'N/A')}")
        print(f"    Control Level : {desc.get('control', 'N/A')}")
        print(f"    State Mgmt    : {desc.get('state', 'N/A')}")
        print(f"    Strengths     : {desc.get('strengths', 'N/A')}")
        print(f"    Best For      : {desc.get('best_for', 'N/A')}")

    print("\n")
    print("=" * 70)
    print("  KEY DIFFERENCES SUMMARY")
    print("=" * 70)
    print("""
  LangGraph     → Maximum control. You define every node and edge. Best when you
                  need deterministic, auditable, compliance-grade routing.

  OpenAI SDK    → Convention over configuration. Fast to build. LLM decides
                  handoffs. Best for OpenAI-native apps with voice support.

  CrewAI        → Team metaphor. Agents have roles, goals, backstories. Sequential
                  or hierarchical task flow. Best for content/creative pipelines.

  Microsoft AF  → AutoGen's successor. Conversation as orchestration, plus typed
                  workflows. Round-robin or LLM-selected speakers. Azure-native.

  Google ADK    → Pipeline primitives: ParallelAgent, SequentialAgent, LoopAgent.
                  Explicit structure meets GCP-native tooling and Gemini models.

  Pydantic AI   → Types as the contract. Every stage boundary is a validated Pydantic
                  model, not a string, so a malformed LLM response fails fast instead
                  of flowing downstream. Graph declares map/join/decision explicitly.

  Strands       → Model-driven. Give a coordinator its specialists as tools and let
                  the model plan the order. Least code of the eight. AWS-native.

  Claude SDK    → The Claude Code agent loop as a library. Subagents, in-process MCP
                  tools, permission modes and a USD budget cap. Claude models only.

  DECISION GUIDE:
    Deterministic routing + compliance?   → LangGraph
    OpenAI ecosystem + voice?             → OpenAI Agents SDK
    Content/creative team workflow?       → CrewAI
    Multi-agent debate + Azure?           → Microsoft Agent Framework
    Google Cloud + Gemini + pipelines?    → Google ADK
    Type safety + structured output?      → Pydantic AI
    AWS + model plans the steps?          → Strands Agents
    Claude + tool permissions + MCP?      → Claude Agent SDK
""")
    if os.getenv("LANGCHAIN_API_KEY"):
        project = os.getenv("LANGCHAIN_PROJECT", "compare-adks")
        print(f"  LangSmith traces  → https://smith.langchain.com/projects/{project}")
        print()
