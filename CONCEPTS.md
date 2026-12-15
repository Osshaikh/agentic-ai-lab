# Concepts — The 5-Minute Mental Model

Read this once before running Module 1. Every lab in this workshop maps directly to one idea on this page.

---

## 1. What Is an AI Agent?

A plain **LLM** is just a function: text in → text out. It cannot take actions, cannot remember yesterday, and cannot check its own work.

An **Agent** wraps that LLM in a loop and gives it three superpowers:
1. **Tools** — it can *act* (call Python functions, query APIs, search docs).
2. **Memory / Context** — it can *remember* across turns and sessions.
3. **Control Flow** — it can *plan*, track todos, call tools repeatedly, and stop only when done.

> **Agent = Model + Instructions + Tools + a Loop that runs until done.**

```
              ┌──────────────┐   tool call    ┌────────────┐
  question ─► │  Call Model  │ ─────────────► │  Run Tool  │
              └──────┬───────┘ ◄───────────── └────────────┘
                     │ final answer  (tool result fed back)
                     ▼
                  Response
```

---

## 2. Context Engineering (Module 3)

A model only knows what fits inside its **context window** on the current call. **Context engineering** is choosing *what* goes in and *when*:

| Technique | Plain-English Meaning | Framework Class |
| :--- | :--- | :--- |
| **Sessions** | Remember earlier messages in the current chat | `agent.create_session()` |
| **Context Providers** | Automatically inject facts before each model call & save new facts after | `ContextProvider` |
| **Skills** | Keep detailed playbooks & scripts on disk; load them **only when needed** | `SkillsProvider`, `FileSkillsSource`, `InlineSkill` |
| **Compaction** | Summarize old turns before the conversation overflows the context window | `CompactionProvider` |

---

## 3. The Agent Harness (Module 4 ★)

Once you build a few agents, you end up wiring the same plumbing every time (history, compaction, todos, plan/execute mode, file memory, approvals, skills, telemetry).

`create_harness_agent(...)` gives you all of those **batteries included** in one call.

> **Important for Reasoning Models (like GPT-6):**
> The harness starts every new session in **`plan` mode** by default. Strict reasoning models obey `plan` mode and refuse to write files or spawn sub-agents until you approve and switch to **`execute` mode** (`set_agent_mode(session, "execute")`). In Module 4 you'll see both modes in action!

---

## 4. Multi-Agent Orchestration (Module 5)

When one agent has too many jobs, split the work across focused specialists:
- **Sequential:** Writer → Reviewer (pipeline)
- **Fan-out:** Intake → Optimist + Skeptic + Risk Analyst (multiple perspectives)
- **Typed Graph:** Plain Python `Executor` nodes wired with edges for deterministic logic
- **Handoff:** Triage router transfers the user directly to the right specialist (`billing` or `technical`)

---

## 5. Measure, Guard, and Ship (Modules 6–8)

- **Module 6 (Evaluation):** Stop judging agents "by vibes." Run them against a **golden dataset** (known inputs, required tool calls, required facts, forbidden hallucinations) and gate regressions in CI.
- **Module 7 (Operationalize):** Wrap model calls in **middleware** (token tracking, secret-blocking guardrails) and **OpenTelemetry spans** so you can see and control everything in production.
- **Module 8 (Capstone):** Combine tools + harness + middleware + tracing + a runnable CI quality gate in one complete app.

```
M1 Build ──► M2 Act (Tools) ──► M3 Remember (Context) ──► M4 Assemble (Harness)
                                                                 │
                                                 M5 Collaborate (Multi-Agent)
                                                                 │
                                       M6 Measure ──► M7 Operate ──► M8 Ship
```

Ready? Head to **[Module 1 · Your First Agent](labs/01_first_agent/README.md)**!
