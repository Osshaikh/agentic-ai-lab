# Module 7 · Operationalizing

> **Goal:** Add production visibility and safety to agents with middleware (token usage logging & secret-blocking guardrails) and custom OpenTelemetry scenario spans.
> **Time:** ~15 minutes

## Scripts to Run

### 1. Token Usage Middleware (`@chat_middleware`)
```bash
python labs/07_operationalize/01_usage_middleware.py
```
**What to notice:** Because the agent calls `get_weather`, you see **two** `[usage]` lines — one for the tool-call turn and one for the final answer! With a reasoning model like GPT-6, you'll also see `reasoning_output_token_count`.

### 2. Guardrail Middleware (Block Passwords Before Calling the Model)
```bash
python labs/07_operationalize/02_guardrail_middleware.py
```
**What to notice:** The first question passes through to the model (`Paris.`). The second question contains `"password"`, so the middleware short-circuits before calling the LLM and returns a safe canned refusal.

### 3. Custom OpenTelemetry Scenario Span
```bash
TRACE_BACKEND=console python labs/07_operationalize/03_custom_tracing_span.py
```
**What to notice:** Wraps an agent run inside your own `"Scenario: trip planning"` parent span so all nested model and tool spans appear under one trace.

## Try It Yourself
1. Add `"api_key"` and `"ssn"` to the blocked word list in `02_guardrail_middleware.py`.
2. In `01_usage_middleware.py`, add a `time.perf_counter()` timer inside `print_usage` to log latency in milliseconds per model hop.

---
Next → **[Module 8 · Capstone & Hosting](../08_capstone/README.md)**
