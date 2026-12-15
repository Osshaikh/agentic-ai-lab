# Module 4 · The Agent Harness ★

> **Goal:** Explore every "battery" inside `create_harness_agent`: todos, plan/execute mode, durable file memory, scoped file access, auto-approval rules, skills, web search, background sub-agents, compaction, and completion loops.
> **Time:** ~30 minutes

## Key Lesson for Reasoning Models (like GPT-6)

Every harness session starts in **`plan` mode** by default. Strict reasoning models obey `plan` mode and will *propose* actions instead of writing files or launching sub-agents until your app calls `set_agent_mode(session, "execute")`.

Every script below shows you **explicitly** when we stay in `plan` mode vs. switch to `execute` mode!

## Scripts to Run

### 1. Harness Anatomy, Compaction Budgets & Telemetry Source
```bash
python labs/04_agent_harness/01_harness_anatomy.py
```
Inspects the context providers, middleware, auto-attached tools, compaction strategy, and custom OTel source name (zero model calls — runs instantly!).

### 2. Todos, Plan vs. Execute Mode, and Completion Loop
```bash
python labs/04_agent_harness/02_todos_and_modes.py
```
The agent creates a 3-item plan in `plan` mode, then you flip to `execute` mode and watch `todos_remaining` loop until all 3 items are `[x]` complete.

### 3. Durable File Memory & Scoped Folder Access (`sales.csv` → `summary.md`)
```bash
python labs/04_agent_harness/03_memory_and_files.py
```
Saves infrastructure facts to `infra.md` and recalls them on a later turn, then analyses `sales.csv` and writes `summary.md` inside a scoped folder.

### 4. Tool Approval Gating, Auto-Approval Rules & Harness Skills
```bash
python labs/04_agent_harness/04_approvals_and_skills.py
```
Demonstrates three layers: gated writes (paused for approval), rule-based auto-approval (`.txt` auto-approved, `.md` still paused), and `SkillsProvider` inside a harness.

### 5. Custom Tools, Web Search & Background Sub-Agents
```bash
python labs/04_agent_harness/05_tools_search_and_subagents.py
```
Combines your own `@tool` (`get_stock_price`), hosted web search (when supported by your provider), and a background `QuoteAgent` sub-agent.

## Try It Yourself
1. In `03_memory_and_files.py`, comment out `set_agent_mode(data_session, "execute")` and re-run to watch GPT-6 strictly obey `plan` mode instead of writing `summary.md`!
2. In `04_approvals_and_skills.py`, update `approve_txt_writes` to also allow `.md` files and verify `report.md` gets written automatically.

---
Next → **[Module 5 · Multi-Agent Orchestration](../05_orchestration/README.md)**
