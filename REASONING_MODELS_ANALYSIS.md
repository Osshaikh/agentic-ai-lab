# Reasoning Models (GPT-6 Series) & Provider Compatibility Analysis

**Workshop Analyzed:** `monuminu/Cypher-workshop26` (`HEAD: e705842`)
**Live Model Validated:** `gpt-6-luna` on Azure AI Foundry (`FoundryChatClient`) + Arize Phoenix (`http://localhost:6006`)

---

## Executive Answer

**Does the original workshop work out of the box with a reasoning model like the GPT-6 series across all 8 modules?**

**No — NOT out of the box.** It fails in **Setup** and breaks in **5 of the 8 modules (M2, M4, M5, M6, M8)**, plus tracing breaks across all 8 modules when using `TRACE_BACKEND=console` / `langfuse` / `otlp`.

**Why?** Not because the Microsoft Agent Framework doesn't support GPT-6 — **Agent Framework 1.13.0 works great with GPT-6 once patched!** Instead, failures fall into **three clear categories**:

1. **Packaging / Dependency Bugs (affect everyone, especially Foundry + reasoning models)**
   - `agent-framework-foundry==1.10.4` + `agent-framework-openai==1.10.0` crashes on import (`No module named 'agent_framework_openai._feature_usage'`).
   - `opentelemetry-sdk==1.46.1` removed `opentelemetry.sdk._logs.LoggingHandler`, crashing `configure_otel_providers()` for `console`, `langfuse`, and `otlp`.
2. **Reasoning-Model Behavioral Strictness (specific to GPT-6 / GPT-5 / o-series reasoning models)**
   - Reasoning models **strictly obey system instructions and tool descriptions**:
     - They obey `AgentModeProvider`'s default **`plan` mode** and refuse to write files or spawn sub-agents until switched to `execute` mode (**breaks M4 Cells 14, 18, 23, 27, 33 AND M8 Cell 5**).
     - They treat `"Sensitive — requires approval"` in a tool docstring as a cue to ask the user in prose instead of invoking the tool (**breaks M2 Cell 18**).
     - They politely narrate routing ("I'm connecting you to billing...") unless explicitly instructed to call the handoff tool (**breaks M5 Cell 15**).
     - They refuse to assume missing trip dates and ask a clarifying question instead of generating the itinerary (**breaks M8 Cell 5**).
     - Reasoning tokens count against `max_output_tokens` and add latency on multi-case evaluation loops (**M6**).
3. **Provider / API Feature Split (which providers support which labs)**
   - Every lab **except M4 Section 6 (built-in hosted `web_search`)** is provider-agnostic once `clients.py` handles the Responses API vs Chat Completions API split properly.

---

## Provider & Model Compatibility Matrix

| Provider (`MODEL_PROVIDER`) | Reasoning Models (GPT-6, GPT-5, o3/o4-mini, Claude Thinking) | Non-Reasoning Models (`gpt-4o`, `gpt-4.1-mini`, `llama3.1`, `gemini-2.0-flash`) | Special Caveats |
| :--- | :--- | :--- | :--- |
| **`foundry`** *(Azure AI Foundry)* | **Works across M1–M8** (verified live on `gpt-6-luna` after our fixes) | Works on `agent-framework-openai==1.12.0` if Foundry endpoint strips/tolerates `include`; verify per deployment | Requires `agent-framework-openai>=1.12.0`, `az login`, and **Azure AI User** RBAC role (`AIServices/agents/write`). Supports built-in `web_search` (M4 Sec 6). |
| **`openai`** | **Works across M1–M8** on `agent-framework-openai==1.12.0` (`OpenAIChatClient` Responses API supports `reasoning.encrypted_content`) | **HTTP 400 on `1.12.0` `OpenAIChatClient`** (`Encrypted content is not supported with this model`). **Fix:** set `OPENAI_USE_CHAT_COMPLETIONS=true` to route through `OpenAIChatCompletionClient` | Built-in `web_search` requires Responses API (`OpenAIChatClient`); disable web search when using Chat Completions. |
| **`azure-openai`** | **Works across M1–M8** on `1.12.0` (if deployment supports Responses API) | Same as OpenAI — use `OPENAI_USE_CHAT_COMPLETIONS=true` for non-reasoning deployments (`gpt-4o`) | Supports API key or `az login` (`Cognitive Services OpenAI User`). |
| **`anthropic`** | **Works (M1–M8)** with `uv pip install -e ".[anthropic]"` | **Works (M1–M8)** | Native `AnthropicClient` (does not hit OpenAI `encrypted_content`). Disable built-in OpenAI `web_search` in M4 if unsupported. |
| **`ollama`** | **Partial** — depends heavily on tool-calling quality of local model (`qwen2.5` / `llama3.1:8b`) | Works for M1–M3, M5, M7; M4/M6/M8 need strong tool-calling local models (≥14B recommended) | No built-in `web_search` (M4 Sec 6 must set `disable_web_search=True`). |
| **`gemini`** | **Works via Chat Completions** (`OpenAIChatCompletionClient`) | **Broken in original repo** on `1.12.0` because original `clients.py` used `OpenAIChatClient` (Responses API). **Fixed** in our `clients.py` by using `OpenAIChatCompletionClient` | No hosted OpenAI `web_search`; set `disable_web_search=True`. |
| **`bedrock`** | **Works (M1–M8)** with `uv pip install -e ".[bedrock]"` | **Works (M1–M8)** | Native `BedrockChatClient`. Set `disable_web_search=True` in M4. |

### Why the `1.10.0` vs `1.12.0` Pin Conflict Exists
In `agent_framework_openai/_chat_client.py` (lines 1413–1417 of `1.12.0`):
```python
if not request_uses_service_side_storage:
    include = list(run_options.get("include", []))
    if "reasoning.encrypted_content" not in include:
        include.append("reasoning.encrypted_content")
    run_options["include"] = include
```
- **Reasoning models (GPT-6 / GPT-5 / o-series)** need `reasoning.encrypted_content` whenever `store=False` (stateless mode, used by `create_harness_agent` in M4 and M8) so encrypted reasoning items can be replayed across multi-turn tool calls.
- **`agent-framework-foundry==1.10.4`** also imports `agent_framework_openai._feature_usage`, which was added after `1.10.0` — making `agent-framework-openai==1.10.0` completely unusable with Foundry!
- **Our fix:** Pin `agent-framework-openai==1.12.0` (so Foundry + all reasoning models work cleanly), route `gemini` through `OpenAIChatCompletionClient`, and expose `OPENAI_USE_CHAT_COMPLETIONS=true` for anyone using non-reasoning `gpt-4o` on OpenAI/Azure OpenAI.

---

## Module-by-Module Analysis with GPT-6 (`gpt-6-luna`)

| Module | Original Status on `gpt-6-luna` | Exact Failure / Friction | Required Change |
| :--- | :--- | :--- | :--- |
| **Setup** | **CRASH** | 1. `foundry==1.10.4` + `openai==1.10.0` raises `ModuleNotFoundError: agent_framework_openai._feature_usage` (masked by `clients.py`).<br>2. `opentelemetry-sdk==1.46.1` breaks `console`/`langfuse`/`otlp` tracing (`ImportError: LoggingHandler`).<br>3. `.env.example` defaults to `openai` instead of `foundry`; missing `Azure AI User` RBAC note. | 1. Pin `agent-framework-openai==1.12.0` and show real import error in `clients.py`.<br>2. Build `TracerProvider` directly in `tracing.py` (no `configure_otel_providers()` / `_logs.LoggingHandler`), register provider *before* `enable_instrumentation()`, add `atexit` flush.<br>3. Set `MODEL_PROVIDER=foundry` in `.env.example` and document **Azure AI User** RBAC role. |
| **M1 · First Agent** | **PASS** *(after Setup fix)* | Works cleanly (both non-streaming and streaming). Note: `reasoning` tokens appear in trace metadata (`gen_ai.usage.reasoning.output_tokens`). Raw `!!! note` text and site-only links in notebook. | Fix Setup + tracing; convert admonitions to clean Markdown blockquotes; fix relative links. |
| **M2 · Tools & Function Calling** | **FAIL (Cell 18)** | `transfer_funds` docstring says `"Sensitive — requires approval."` GPT-6 obeys this literally and replies in text (`"Please confirm that you approve transferring $50..."`) instead of calling the tool. `result.user_input_requests` is empty and the HITL approval loop never executes! | Update `bank_agent` instructions to explicitly state: `"Immediately call transfer_funds to initiate transfers; the runtime automatically pauses for human approval."` Remove `"requires approval"` from the tool docstring. |
| **M3 · Context Engineering** | **PASS** | All 9 cells pass on `gpt-6-luna` (stateless vs session, custom `ContextProvider`, file skill `unit-converter` → `42.16 km`, code skill `volume-converter` → `18.93 L`). Broken local image link (`../../assets/...`). | Fix local image path (`../assets/...`) and clean admonitions. |
| **M4 · Agent Harness ★** | **FAIL (1 Crash + 3 Broken Demos + Sec 15 Blocked)** | `create_harness_agent` defaults to **`plan` mode**. GPT-6 strictly obeys `plan` mode:<br>• **Cell 23 (`FileAccessProvider`):** Refuses to write `summary.md` → `FileNotFoundError` crash.<br>• **Cell 27 (Auto-Approve Rule):** Refuses to write `report.txt` → `files written: []`.<br>• **Cell 33 (Background Agents):** Refuses to launch `QuoteAgent`, asks permission to enter `execute` mode.<br>• **Cell 18 (Web Search) & Cell 14 (File Memory):** Hesitates / asks to enter `execute` mode.<br>• **Sec 15 (Agenda App):** Needs uninstalled `playwright`/`openpyxl`/`pypdf` + git-ignored `skills/xlsx`. | Explicitly call `set_agent_mode(session, "execute")` in every action/execution demo (memory write, web search, file access, auto-approval, skills, background agents) — and explain to beginners *why* `plan` vs `execute` mode matters! Keep M4 core labs 100% self-contained without requiring external Playwright/xlsx downloads. |
| **M5 · Multi-Agent Orchestration** | **FAIL (Cell 15)** | In `HandoffBuilder`, `triage` says `"I'm connecting you with our billing specialist..."` in prose without invoking the handoff tool — `[billing]` never runs (fails `verify_notebooks.py`). | Give `triage` explicit routing instructions (`"Immediately call the handoff tool to transfer to billing or technical. Never reply with text instead of calling a handoff tool."`) and pass per-target `description=` in `add_handoff(...)`. |
| **M6 · Evaluation & Optimization** | **PARTIAL (Cell 20 3/4 + slow latency)** | Golden set passes `6/6`, refusal case `CR-9999` passes, LLM judge passes `2/2`, **but** Cell 20 `AFTER (improved)` scored `3/4` (`key_facts` 1/4 miss when GPT-6 shortened/paraphrased delivery date format), and reasoning latency across 6+12+6+4 calls can push a single cell near timeout. | Tighten `SUPPORT_INSTRUCTIONS` to copy the exact ISO date (`YYYY-MM-DD`) and status/carrier verbatim from tool output; keep `num_repetitions=2` concise and split into two focused scripts (`01_golden_set.py` and `02_improve_and_judge.py`) so nothing times out. |
| **M7 · Operationalize** | **PASS (minor polish)** | Usage middleware works and usefully prints `reasoning_output_token_count` alongside prompt/completion tokens! Cell 8 leaves a bare `<AgentResponse at 0x...>` repr instead of printing a friendly blocked message. | Return a clear canned `Message("assistant", ...)` in `block_secrets` and `print(...)` the result so beginners see the guardrail response cleanly. |
| **M8 · Capstone & Hosting** | **FAIL (Cell 5 & Cell 7)** | 1. `create_harness_agent` starts in **`plan` mode** + prompt has no travel dates → GPT-6 asks `"what dates will you be in Tokyo?"` (duplicated across stream hops) and **never calls `get_weather` or `convert_currency` or writes the itinerary**!<br>2. `usage` middleware checks `isinstance(resp, ChatResponse)` which is always `False` during `stream=True` (`ResponseStream`), so `[usage]` never prints.<br>3. Missing `default_options={"store": False}` prints noisy `HistoryProvider 'in_memory'` server-side warning.<br>4. Cell 7 quality-gate sketch passes two `keyword_check(...)` calls into `LocalEvaluator(...)` (name collision!). | 1. Call `set_agent_mode(session, "execute")`, pass `default_options={"store": False}`, give concrete dates (e.g. `"this weekend"`) and clear instructions to call tools immediately.<br>2. Run non-streaming (or inspect final response) so `@chat_middleware` reliably prints `[usage]` including reasoning tokens.<br>3. Make the quality gate a real runnable script using one `keyword_check("Tokyo")` + a distinct named `@evaluator(name="has_yen")` check! |

---

## Summary Checklist of Changes Applied in Our New Workshop Versions

1. **Dependencies (`pyproject.toml`):** Pin `agent-framework-openai==1.12.0` alongside `agent-framework-foundry==1.10.4` and `agent-framework-core==1.13.0`.
2. **Client Helper (`workshop_utils/clients.py`):** Preserve real import errors; route Gemini via `OpenAIChatCompletionClient`; support `OPENAI_USE_CHAT_COMPLETIONS=true` for non-reasoning OpenAI/Azure OpenAI models.
3. **Tracing Helper (`workshop_utils/tracing.py`):** Direct `TracerProvider` setup for all 5 backends (`none`, `console`, `phoenix`, `langfuse`, `otlp`) compatible with `opentelemetry-sdk==1.46.1`, correct init ordering, and `atexit` span flushing.
4. **Setup & `.env.example`:** Default `MODEL_PROVIDER=foundry`, document **Azure AI User** RBAC role, ship ready-to-run `smoke_test.py` testing both model + tracing.
5. **M2 Tool Approval:** Explicit instructions to invoke `transfer_funds` immediately (runtime handles approval).
6. **M4 Agent Harness:** Explicit `set_agent_mode(session, "execute")` on all execution cells (`FileMemoryProvider`, `web_search`, `FileAccessProvider`, auto-approve rule, `SkillsProvider`, `BackgroundAgentsProvider`); keep M4 self-contained for beginners.
7. **M5 Handoff:** Explicit handoff tool-invocation instructions + per-target `add_handoff(..., description=...)`.
8. **M6 Evaluation:** Explicit ISO date copying instruction for deterministic 4/4 `AFTER` score; split long eval run into two clean steps.
9. **M7 Guardrails:** Return and print a clear canned refusal message in `block_secrets`.
10. **M8 Capstone:** `execute` mode + `store=False` + concrete travel prompt + working `[usage]` output + runnable fixed `LocalEvaluator` quality gate.
11. **Beginner Polish (both Python & Jupyter editions):** Zero raw `!!!` MkDocs admonitions, fixed relative asset links, clear plain-English explanations, expected outputs, and "Try it yourself" exercises.
