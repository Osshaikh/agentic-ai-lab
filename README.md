# Build AI Agents from Scratch — Beginner Workshop (Python + Jupyter Editions)

A hands-on, beginner-friendly workshop on building reliable AI agents with the open-source **[Microsoft Agent Framework](https://github.com/microsoft/agent-framework)** (Python).

This edition is **fully verified with reasoning models (GPT-6 series, e.g., `gpt-6-luna`)** as well as standard chat models, and gives you **two complete ways** to run every lab:

1. **Plain Python Edition (`labs/`) — Zero Jupyter required!** Just run normal `.py` files from any terminal (`python labs/01_first_agent/01_hello_agent.py`). Recommended for beginners.
2. **Fixed Jupyter Edition (`notebooks/`)** — Updated `.ipynb` notebooks with all dependency, tracing, and reasoning-model bugs fixed.

---

## Quick Start (5 Minutes)

See **[SETUP.md](SETUP.md)** for full instructions, or run:

```bash
uv venv --python 3.12 .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
uv pip install -e .
cp .env.example .env               # fill in your provider (Foundry, OpenAI, etc.)
az login                           # only if using Azure AI Foundry / Azure OpenAI
python smoke_test.py               # confirm your model + tracing work!
```

Read **[CONCEPTS.md](CONCEPTS.md)** (5-minute mental model), then start **Module 1**!

---

## Workshop Roadmap (M1 → M8)

| Module | Plain Python (No Jupyter!) | Jupyter Notebook | What You'll Build |
| :--- | :--- | :--- | :--- |
| **M1 · Your First Agent** | [`labs/01_first_agent/`](labs/01_first_agent/README.md) | [`notebooks/01-first-agent.ipynb`](notebooks/01-first-agent.ipynb) | Your first agent, non-streaming & streaming, and tracing |
| **M2 · Tools & Function Calling** | [`labs/02_tools/`](labs/02_tools/README.md) | [`notebooks/02-tools.ipynb`](notebooks/02-tools.ipynb) | `@tool` functions, multi-tool loops, MCP servers, human approval |
| **M3 · Context Engineering** | [`labs/03_context_engineering/`](labs/03_context_engineering/README.md) | [`notebooks/03-context-engineering.ipynb`](notebooks/03-context-engineering.ipynb) | Sessions, custom memory (`ContextProvider`), file & code skills |
| **M4 · The Agent Harness ★** | [`labs/04_agent_harness/`](labs/04_agent_harness/README.md) | [`notebooks/04-agent-harness.ipynb`](notebooks/04-agent-harness.ipynb) | `create_harness_agent`: todos, plan/execute modes, file memory, file access, approvals, skills, web search, background sub-agents, compaction |
| **M5 · Multi-Agent Orchestration** | [`labs/05_orchestration/`](labs/05_orchestration/README.md) | [`notebooks/05-orchestration.ipynb`](notebooks/05-orchestration.ipynb) | Sequential pipelines, fan-out panels, typed executor graphs, triage-to-specialist handoff |
| **M6 · Evaluating & Optimizing** | [`labs/06_evaluation/`](labs/06_evaluation/README.md) | [`notebooks/06-evaluation.ipynb`](notebooks/06-evaluation.ipynb) | Golden datasets, custom checks, refusal testing, before/after improvement loop, LLM-as-judge |
| **M7 · Operationalizing** | [`labs/07_operationalize/`](labs/07_operationalize/README.md) | [`notebooks/07-operationalize.ipynb`](notebooks/07-operationalize.ipynb) | Token usage middleware, secret-blocking guardrails, custom OpenTelemetry spans |
| **M8 · Capstone & Hosting** | [`labs/08_capstone/`](labs/08_capstone/README.md) | [`notebooks/08-capstone.ipynb`](notebooks/08-capstone.ipynb) | Full TripPlanner agent + runnable CI quality gate + hosting overview |

---

## Included Presenter & Site Resources
- **Slides:** [`slides/`](slides/README.md) (`Cypher-2026-AgentHarness.pptx`, `Cypher-2026-Agentic-AI.pptx`)
- **Opening App Demo:** [`opening-demo/`](opening-demo/README.md) (side-by-side basic vs. harness agent FastAPI app)
- **MkDocs Workshop Site:** [`docs/`](docs/) + `mkdocs.yml` (uses the same fixed GPT-6 notebooks in `docs/modules/`)
- **Reasoning-Model Audit:** **[REASONING_MODELS_ANALYSIS.md](REASONING_MODELS_ANALYSIS.md)** — full module-by-module audit of GPT-6 & provider compatibility.

## Verify Everything Automatically

```bash
python run_all.py             # run every plain-Python lab (M1–M8)
python run_all.py --only 01 02
```
