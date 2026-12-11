# MidwestBank AML Compliance Pipeline 
### 8 ADK (Agent Development Kit) Framework Comparison

Runs the same **Bank Secrecy Act (BSA) / Anti-Money Laundering (AML) compliance reporting pipeline** using eight different agentic AI frameworks side by side, then displays a comparison of architecture, timing, and key differences.

## Business Case

**MidwestBank** 
The MidwestBank is a mid-size U.S. commercial bank headquartered in Kansas City, Missouri:

→ Total assets: $8 billion

→ Employees: 500 across 42 branches

→ Customers: 5,000+ active accounts

→ Primary regulators: FinCEN (BSA/AML), Office of the Comptroller of the Currency (OCC) for safety & soundness, and State Banking Department

## The Problem: Quarterly Report Generation

MidwestBank's 6-person compliance team faces a recurring crisis every quarter:

| Pain Point | Current Reality |
|------------|-----------------|
| **Manual data extraction** |	Pull data from 5 separate systems (core banking, AML platform, Know Your Customer (KYC) database, Suspicious Activity Report (SAR) system, risk engine) |
| **Report assembly time** |	4 full weeks per quarterly cycle for 3 different regulators |
| **Numerical errors** |	8-12 copy-paste errors per report (wrong totals, stale percentages) |
| **Terminology drift**	| Inconsistent use of regulatory terms across sections (e.g., mixing Customer Due Diligence "CDD" and "KYC" incorrectly) |
| **Cross-reference failures** | Section 2 may cite a number that contradicts Section 5 |
| **Regulatory risk**	| Q2 2024 error triggered a formal inquiry, costing 200+ hours of remediation |



## The Solution: AI-Powered Compliance Report Generator
We will build an Agentic AI system that:

→ Reads the regulator's template and dynamically plans which sections to generate

→ Dispatches 5 specialist workers for AML, KYC, SAR, Risk, and Remediation in parallel

→ Evaluates each section for numerical accuracy, terminology compliance, and cross-reference integrity

→ Iterates up to 3 times per section until quality passes all checks

→ Pauses for a compliance officer to review the final report before submission


## Results and Impact
The impact metrics below are benchmark-based estimates informed by consulting-firm research and comparable enterprise AI automation programs in financial services, compliance, and workflow transformation:

→ Reduced manual work by **35–45%** through automated data extraction and parallel agent orchestration.

→ Improved reporting accuracy by **50–70%** by validating numbers, terminology, and cross-references.

→ Increased operational efficiency by **40%** by shifting staff from manual assembly to exception review.

→ Shortened quarterly report turnaround by **25–35%**, accelerating regulator-ready delivery.

→ Lowered compliance risk by introducing structured review and iterative quality checks.


## The Architecture

```mermaid
flowchart TD
  T[Regulator template<br/>FinCEN / OCC / State] --> P[Planner<br/>picks the sections to generate]
  P --> W1[AML worker] & W2[KYC worker] & W3[SAR worker] & W4[Risk worker] & W5[Remediation worker]
  W1 & W2 & W3 & W4 & W5 --> E{Evaluator<br/>numbers, terminology,<br/>cross-references}
  E -- fails, up to 3 tries --> P
  E -- passes --> S[Synthesizer<br/>assembles the report]
  S --> H[Compliance officer review]
  H --> R[Submit to regulator]
```




## The Pipeline:

1. Analyze transaction data for suspicious activity and Currency Transaction Report (CTR) eligibility
2. Review SAR (Suspicious Activity Report) filing status
3. Assess KYC/CDD compliance (expired, pending, Politically Exposed Person (PEP) customers)
4. Detect AML patterns (structuring, layering, high-velocity)
5. Generate a structured regulatory compliance report


## ADK Frameworks

| # | Framework | Orchestration Model |
|---|-----------|--------------------|
| 1 | **LangGraph** | Graph (nodes + edges, Send fan-out) |
| 2 | **OpenAI Agent SDK** | Handoff-based (triage → specialists) |
| 3 | **CrewAI** | Role-based sequential pipeline |
| 4 | **Microsoft Agent Framework** | Group chat (round-robin selection function) |
| 5 | **Google ADK** | Parallel + Sequential + Loop agents |
| 6 | **Pydantic AI** | Typed agents inside a pydantic-graph state machine |
| 7 | **Strands Agents** | Model-driven: coordinator calls specialist agents as tools |
| 8 | **Claude Agent SDK** | Lead agent delegates to subagents (Claude model) |

> **2026 lineup.** AutoGen is in maintenance mode, so its runner was replaced by
> Microsoft Agent Framework, its successor. The MAF runner keeps AutoGen's round-robin
> group chat so the row stays comparable, but its analysts now call the shared tools
> themselves instead of receiving pre-fetched data.
>
> The official replacement for Semantic Kernel is the Microsoft Agent Framework (MAF),
> released in 2026 as its unified successor for building AI agents across .NET and Python.
> It merges Semantic Kernel and AutoGen into a single SDK with a simplified API, better
> performance, and long-term support commitments.
> ([Microsoft Agent Framework overview](https://learn.microsoft.com/en-us/agent-framework/overview/))

### Why Pydantic AI is different

The other seven runners pass **raw strings** between stages: a worker returns text, the
next stage parses or re-prompts on it. Pydantic AI makes every stage boundary a
**validated Pydantic model** — `SectionDraft`, `QualityReview`, `FinalReport`. A malformed
LLM response fails validation and is retried automatically, instead of flowing downstream
as plausible-looking garbage. For a compliance filing, that difference is the whole point.

Two more things it does that no other runner here does:

- **Dependency injection** — `ComplianceDeps` (carrying the live `RunMetrics`) is injected
  into every agent and every tool via `RunContext`, so tools record their own usage instead
  of mutating module globals.
- **The retry decision is a typed field.** The review loop branches on
  `QualityReview.approved: bool`, not on text parsed out of a model response.

The pipeline shape is declared up front with `pydantic-graph`, using its native `.map()`
fan-out and `join` fan-in rather than hand-rolled concurrency:

```mermaid
stateDiagram-v2
  direction TB
  plan_sections
  state map <<fork>>
  draft_section
  state reduce_list_append <<join>>
  review_sections
  state decision <<choice>>
  synthesize

  [*] --> plan_sections
  plan_sections --> map
  map --> draft_section
  draft_section --> reduce_list_append
  reduce_list_append --> review_sections
  review_sections --> decision
  decision --> plan_sections
  decision --> synthesize
  synthesize --> [*]
```

That diagram is not hand-drawn — it is generated from the graph itself:

```bash
python -c "from runners.pydantic_ai_runner import render_graph; print(render_graph())"
```

## Setup

**Python 3.11+ required.** Tested on Python 3.13.13.

```bash
# 1. Enter the project directory
cd Compare-ADKs-Project

# 2. Create virtual environment
python -m venv .venv
source .venv/bin/activate      # macOS/Linux
# .venv\Scripts\activate       # Windows

# 3. Install dependencies (two-phase — see note below)
bash install.sh

# 4. Configure API keys
cp .env.example .env
# Edit .env and add OPENAI_API_KEY, plus ANTHROPIC_API_KEY for the Claude Agent SDK
```

<img alt="install.sh verifies all 9 framework imports" src="docs/screenshots/01-setup-install.png" width="900" />



> **Why two phases?** `crewai 1.14.6` pins `opentelemetry-api~=1.34.0` but
> `google-adk 2.2.0` requires `>=1.36`. These are mutually exclusive in a
> single `pip install` pass. `install.sh` installs google-adk first (setting
> opentelemetry to 1.41), then installs crewai with `--no-deps` to bypass the
> stale pin. CrewAI works fine at runtime with opentelemetry 1.41 — the pin
> just hasn't been updated upstream yet.

## Running

```bash
# Run all 8 frameworks sequentially
python main.py

# Run only one framework
python main.py --only langgraph
python main.py --only openai_agents
python main.py --only crewai
python main.py --only maf
python main.py --only google_adk
python main.py --only pydantic_ai
python main.py --only strands
python main.py --only claude_agent_sdk

# Skip a framework
python main.py --skip google_adk
```

## Testing

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Full offline suite — no API key, no network calls
pytest -m "not live"

# With coverage
pytest -m "not live" --cov=shared --cov=comparison --cov=runners

# Live smoke test — hits the real OpenAI API, costs money, needs OPENAI_API_KEY
pytest -m live
```

<img alt="Offline test suite: 210 passed" src="docs/screenshots/02-tests-offline.png" width="900" />



| Layer | What it covers |
|-------|----------------|
| `tests/unit/` | `shared/` business logic (tools, data loader, metrics), comparison report wiring, Pydantic AI's typed models |
| `tests/integration/` | Every framework in `RUNNERS` exposes a valid `run(metrics)`; the Pydantic AI graph builds, renders, and caps its retry loop |
| `tests/smoke/test_smoke_offline.py` | The **entire** Pydantic AI pipeline end to end with zero network, via `pydantic_ai.models.test.TestModel` |
| `tests/smoke/test_smoke_live.py` | All 8 frameworks against the real API (opt-in, `-m live`) |

> **Note on coverage shape.** Pydantic AI ships `TestModel`/`FunctionModel`, so the sixth
> runner gets a genuine LLM-free end-to-end test. The other seven frameworks have no
> comparable built-in test model, and bespoke HTTP mocks for CrewAI/MAF/Google-ADK
> internals would be fragile. So they are covered by offline contract tests plus the
> opt-in live smoke test rather than deep mocked unit tests.

## Expected Output

For each framework, the terminal shows:
```
============================================================
  Now running the pipeline using LangGraph
============================================================
[LangGraph] Report generated (420 words)
# MidwestBank — FinCEN BSA/AML Compliance Report Q4
...
```

At the end (one real run of all 8 on 2026-12-11, the same run as the screenshots below):
```
======================================================================
  ADK FRAMEWORKS COMPARISON — MIDWESTBANK COMPLIANCE PIPELINE
======================================================================
Framework                   Status     Time(s)    LLM Calls    Report Words
----------------------------------------------------------------------
LangGraph                   success    17.3       6            566
OpenAI Agent SDK            success    10.45      4            152
CrewAI                      success    30.22      3            470
Microsoft Agent Framework   success    24.26      5            402
Google ADK                  success    23.16      5            430
Pydantic AI                 success    44.1       19           753
Strands Agents              success    17.88      6            434
Claude Agent SDK            success    22.09      3*           428

ARCHITECTURAL COMPARISON
...
KEY DIFFERENCES SUMMARY
...
```

> Rows 1-7 use `gpt-4o-mini`; the Claude Agent SDK row uses `claude-haiku-5-5` (under $0.01 per run).
> Times vary between runs. Pydantic AI took 44-56 s in 8 runs on 2026-12-11. Each model call
> is capped at 60 s and then retried, so a stalled OpenAI request no longer holds a run for 10 minutes.
> Pydantic AI's reviewer (`gpt-4o-mini`) never approves, even when every figure matches the
> source data, so each run uses all 3 review rounds (19 model calls).
> \* Lead-agent turns only. The SDK does not report its subagents' model calls, so this
> number is not directly comparable with the other rows.

## Project Structure

```
compare-adks/
├── main.py                         # Entry point — run all 8 frameworks
├── shared/
│   ├── data_loader.py              # Load MidwestBank dataset
│   ├── tools.py                    # Shared tool functions
│   └── metrics.py                  # Timing + metrics tracking
├── runners/
│   ├── langgraph_runner.py         # LangGraph implementation
│   ├── openai_agents_runner.py     # OpenAI Agents SDK implementation
│   ├── crewai_runner.py            # CrewAI implementation
│   ├── maf_runner.py               # Microsoft Agent Framework implementation
│   ├── google_adk_runner.py        # Google ADK implementation
│   ├── pydantic_ai_runner.py       # Pydantic AI implementation
│   ├── strands_runner.py           # Strands Agents implementation
│   └── claude_agent_sdk_runner.py  # Claude Agent SDK implementation
├── comparison/
│   └── report.py                   # Comparison report generator
├── tests/
│   ├── conftest.py                 # Shared fixtures + network guard
│   ├── unit/                       # shared/, comparison/, typed models
│   ├── integration/                # Runner contract + graph structure
│   └── smoke/                      # Offline (TestModel) + live end-to-end
├── data/                           # MidwestBank dataset (Lab 10)
│   ├── customers.csv
│   ├── transactions.csv
│   ├── sar_filings.csv
│   ├── prior_findings.csv
│   ├── regulatory_thresholds.json
│   ├── fincen_template.md
│   ├── occ_template.md
│   └── state_template.md
├── .github/workflows/ci.yml        # Lint + offline tests on 3.11 / 3.12
├── .env.example
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

> `pydantic-ai/` may also be present locally — that is a reference clone of the
> upstream [pydantic/pydantic-ai](https://github.com/pydantic/pydantic-ai) library
> (its source, docs, and tests). It is **gitignored** and not part of this project;
> the runner installs `pydantic-ai-slim` from PyPI like any other dependency.

## Notes

- 7 frameworks use `gpt-4o-mini` by default (set `OPENAI_MODEL` in `.env` to override)
- The Claude Agent SDK runs Claude models only. It uses `claude-haiku-5-5` by default
  (set `CLAUDE_MODEL` to override), needs `ANTHROPIC_API_KEY`, ignores local Claude Code
  settings, has every built-in file/shell/web tool switched off, and stops at a $1 budget
- Google ADK uses LiteLLM to route to OpenAI — no `GOOGLE_API_KEY` required
- LangGraph uses `MemorySaver` (in-memory) — no external storage needed
- Strands pins `opentelemetry-instrumentation-threading==0.62b0`; unpinned it pulls
  opentelemetry 1.46 and breaks the 1.41 stack that `install.sh` sets up
- Pydantic AI uses the `pydantic-ai-slim[openai]` package rather than the full
  `pydantic-ai` meta-package, which would pull in `logfire` and its own OpenTelemetry
  stack — colliding with the crewai/google-adk conflict `install.sh` already resolves
- Each runner is independent — no shared state between framework runs

## Platform

Linux / macOS / Windows supported. Python 3.11+.

## The Pipeline

All screenshots live in [`docs/screenshots/`](docs/screenshots/), captured from a real `python main.py` run on 2026-12-11.
Terminal and LangSmith images all come from that same run of the 8 frameworks.

<img alt="Dataset summary and LangGraph run" src="docs/screenshots/03-pipeline-langgraph.png" width="900" />

<img alt="OpenAI Agent SDK and CrewAI runs" src="docs/screenshots/04-pipeline-openai-crewai.png" width="900" />

<img alt="Microsoft Agent Framework and Google ADK runs" src="docs/screenshots/05-pipeline-maf-google-adk.png" width="900" />

<img alt="Pydantic AI run with review loop, and Strands Agents run" src="docs/screenshots/06-pipeline-pydantic-ai-strands.png" width="900" />

<img alt="Claude Agent SDK run" src="docs/screenshots/07-pipeline-claude-agent-sdk.png" width="900" />


## ADK Framework Comparison Results


<img alt="Timing table and architectural comparison" src="docs/screenshots/08-comparison-results.png" width="900" />


<img alt="Key differences and decision guide" src="docs/screenshots/09-comparison-key-differences.png" width="900" />



## Observability

All 8 runners send traces to LangSmith (project `compare-adks`) when `LANGCHAIN_API_KEY` is set.
LangGraph is traced natively, step by step. The other 7 runners appear as one wrapped step each.

<img alt="LangSmith: one trace per framework" src="docs/screenshots/10-langsmith-traces-list.png" width="900" />

<img alt="LangSmith: LangGraph trace with fan-out workers" src="docs/screenshots/11-langsmith-trace-langgraph.png" width="900" />

<img alt="LangSmith: Pydantic AI trace with the generated report" src="docs/screenshots/12-langsmith-trace-pydantic-ai.png" width="900" />

## Author

**Marcos Oliveira** — [LinkedIn](https://www.linkedin.com/in/mfilho1/) | [GitHub](https://github.com/MAOFILHO)
