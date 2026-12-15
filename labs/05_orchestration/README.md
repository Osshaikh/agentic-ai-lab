# Module 5 · Multi-Agent Orchestration

> **Goal:** Coordinate multiple specialized agents using sequential pipelines, fan-out panels, typed executor graphs, and triage-to-specialist handoff.
> **Time:** ~20 minutes

## Scripts to Run

### 1. Sequential Pipeline & Fan-Out Panel
```bash
python labs/05_orchestration/01_sequential_and_fanout.py
```
Runs:
- `WorkflowBuilder` sequential pipeline (`writer` → `reviewer`)
- `WorkflowBuilder` fan-out panel (`intake` → `optimist` + `skeptic` + `risk_analyst`)
- `SequentialBuilder` shortcut (same pipeline without manual edges)

### 2. Typed Low-Level Executor Graph (Zero LLM Calls)
```bash
python labs/05_orchestration/02_typed_graph.py
```
Shows how plain Python `Executor` classes and `@executor` functions wire into typed graphs (`"hello world"` → `"HELLO WORLD"` → `"DLROW OLLEH"`).

### 3. Triage-to-Specialist Handoff (`HandoffBuilder`)
```bash
python labs/05_orchestration/03_handoff.py
```
**What to notice:** `triage` routes a billing complaint directly to `[billing]`, which responds and pauses in `IDLE_WITH_PENDING_REQUESTS` waiting for the customer's follow-up turn.
> **Reasoning-model fix included:** Explicit instructions + per-target handoff descriptions ensure strict models like GPT-6 invoke the handoff tool rather than replying in prose.

## Try It Yourself
1. In `01_sequential_and_fanout.py`, add a fourth reviewer (`cost_analyst`) to the fan-out panel.
2. In `03_handoff.py`, change the customer message to `"My app crashes with error 502 whenever I upload a PDF"` and confirm it routes to `[technical]`.

---
Next → **[Module 6 · Evaluating & Optimizing](../06_evaluation/README.md)**
