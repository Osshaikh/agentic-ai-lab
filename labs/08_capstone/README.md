# Module 8 · Capstone & Hosting

> **Goal:** Combine tools (M2), harness (M4), evaluation (M6), and observability/middleware (M7) into a complete TripPlanner agent, gate it with a runnable CI quality check, and understand hosting options.
> **Time:** ~20 minutes

## Scripts to Run

### 1. Complete TripPlanner Agent (Tools + Harness + Usage Middleware + Tracing)
```bash
python labs/08_capstone/01_trip_planner.py
```
**Fixes included over the original notebook:**
- Calls `set_agent_mode(session, "execute")` and gives concrete dates so strict reasoning models (GPT-6) actually call `get_weather` + `convert_currency` and produce the full 2-day Tokyo itinerary instead of stalling with clarifying questions.
- Sets `default_options={"store": False}` to silence the `HistoryProvider` server-side-history warning.
- Runs non-streaming so `@chat_middleware` reliably prints `[usage]` token stats for every hop!

### 2. Runnable CI Quality Gate
```bash
python labs/08_capstone/02_quality_gate.py
```
Evaluates `TripPlanner` with `keyword_check("Tokyo")` + a distinct named `@evaluator(name="has_yen")` + `tool_calls_present`, then calls `raise_for_status()` so CI fails automatically on regression.

## Hosting Paths (When You're Ready for Production)
Your agent Python code stays identical — hosting just wraps it:
- **A2A protocol** (`agent-framework-a2a`) — expose as an interoperable agent endpoint
- **Azure Functions** (`agent-framework-azurefunctions`) — serverless, scale-to-zero
- **Durable Task** (`agent-framework-durabletask`) — long-running checkpointed workflows
- **Containers** (Azure Container Apps, AKS, Docker) — wrap with FastAPI / uvicorn
- **DevUI** (`agent-framework-devui`) — local interactive chat UI for debugging

## Capstone Challenge
1. Add a third tool `estimate_hotel_budget(nights, style)` to `01_trip_planner.py`.
2. Add a guardrail middleware (from M7) that blocks credit-card numbers or passwords.
3. Add a check to `02_quality_gate.py` verifying that both Day 1 and Day 2 appear in the itinerary!
