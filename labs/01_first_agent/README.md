# Module 1 · Your First Agent

> **Goal:** Create and run your first AI agent, compare normal vs. streaming output, and optionally inspect a trace.
> **Time:** ~10 minutes

## What Is an Agent?

```
Agent = Model (get_chat_client) + Instructions + (Optional) Tools + Loop
```

In Module 1 we start with **no tools**, so the loop runs **one step** (question → model → answer).

## Scripts to Run

Run these from the workshop root folder (with your `.venv` active):

### 1. Hello Agent (non-streaming)
```bash
python labs/01_first_agent/01_hello_agent.py
```
**What to notice:** `await agent.run(...)` waits until the full reply is ready, then prints `"Paris."`.

### 2. Streaming Responses
```bash
python labs/01_first_agent/02_streaming.py
```
**What to notice:** With `stream=True`, tokens print live as the model generates them — just like a chat UI.

### 3. (Optional) See Your First Trace
Set `TRACE_BACKEND=console` (or `TRACE_BACKEND=phoenix` with `uvx arize-phoenix serve` running) in `.env` and re-run `01_hello_agent.py`. Look for `invoke_agent HelloAgent` and `chat <your-model>` spans — including token counts (and reasoning tokens if you use a reasoning model like GPT-6!).

## Try It Yourself
1. Open `01_hello_agent.py` and change `instructions` to a fun persona (e.g. `"You are a pirate captain who speaks in short nautical metaphors."`) and re-run.
2. Ask a two-part question in `02_streaming.py` and watch the tokens stream in.

---
Next → **[Module 2 · Tools & Function Calling](../02_tools/README.md)**
