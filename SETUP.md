# Setup Guide (5 Minutes — No Jupyter Needed!)

Follow these four steps to get your machine ready for all 8 labs.

## Prerequisites
- **Python 3.10 – 3.13** (3.12 recommended)
- [`uv`](https://docs.astral.sh/uv/) (recommended, super fast) or plain `pip`
- Access to **one** model backend: Azure AI Foundry *(default)*, OpenAI, Azure OpenAI, Anthropic, Google Gemini, AWS Bedrock, or local [Ollama](https://ollama.com)

---

## Step 1 — Create a Virtual Environment and Install

### Windows (PowerShell) — Recommended (`uv`)
First install `uv` if needed (it automatically downloads Python 3.12 for you!):
```powershell
powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
# Close and reopen PowerShell, then:
uv venv --python 3.12 .venv
.\.venv\Scripts\Activate.ps1
uv pip install -e .
```
> **PowerShell ExecutionPolicy error?** Run once:
> `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned`
> *(Or in Command Prompt / CMD, run `.venv\Scripts\activate.bat` instead.)*

### macOS / Linux — `uv`
```bash
uv venv --python 3.12 .venv
source .venv/bin/activate
uv pip install -e .
```

### Plain `pip` (if not using `uv`)
- **Windows PowerShell:** `py -3.12 -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -e .`
- **macOS / Linux:** `python3 -m venv .venv && source .venv/bin/activate && pip install -e .`

> **Want to use the Jupyter notebooks (`docs/modules/` or `notebooks/`) too?**
> Install the `[docs]` extra and register the kernel (matches the workshop instruction site):
> ```bash
> uv pip install -e ".[docs]"
> python -m ipykernel install --user --name agentic-ai-lab --display-name "Agentic AI Lab"
> ```

---

## Step 2 — Configure Your Model Provider

Copy the template environment file:
- **Windows (PowerShell):** `Copy-Item .env.example .env`
- **Windows (CMD):** `copy .env.example .env`
- **macOS / Linux:** `cp .env.example .env`

Open `.env` in any editor, set `MODEL_PROVIDER`, and fill in **only** that provider's section:

| `MODEL_PROVIDER` | Required `.env` variables | Extra install? |
| :--- | :--- | :--- |
| `foundry` *(default)* | `FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_MODEL` + run `az login` | Included |
| `openai` | `OPENAI_API_KEY`, `OPENAI_CHAT_MODEL` | Included |
| `azure-openai` | `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_MODEL` (+ key or `az login`) | Included |
| `gemini` | `GEMINI_API_KEY`, `GEMINI_MODEL` | Included |
| `anthropic` | `ANTHROPIC_API_KEY`, `ANTHROPIC_CHAT_MODEL` | `uv pip install -e ".[anthropic]"` |
| `ollama` | `OLLAMA_MODEL` (local, free, no API key) | `uv pip install -e ".[ollama]"` |
| `bedrock` | `BEDROCK_REGION`, `BEDROCK_CHAT_MODEL`, AWS credentials | `uv pip install -e ".[bedrock]"` |

### Azure AI Foundry Checklist (Default Provider)
1. Sign in with Azure CLI:
   ```bash
   az login
   ```
2. Make sure your account has the **Azure AI User** RBAC role on your Foundry project/resource (grants `Microsoft.CognitiveServices/accounts/AIServices/agents/write`).
3. Double-check your `FOUNDRY_PROJECT_ENDPOINT` spelling (exact resource hostname and project name).

### Using a Non-Reasoning Model (like `gpt-4o`) on OpenAI / Azure OpenAI?
Reasoning models (`gpt-6-*`, `gpt-5-*`, `o3`, `o4-mini`) work out of the box. If you use a non-reasoning model like `gpt-4o` on `openai` or `azure-openai` and see `HTTP 400: Encrypted content is not supported with this model`, add this one line to `.env`:
```env
OPENAI_USE_CHAT_COMPLETIONS=true
```

---

## Step 3 — (Optional) Turn On Tracing

By default `TRACE_BACKEND=console` prints OpenTelemetry spans inline so you can inspect every model call, tool call, and token count with zero extra setup. You can switch backends in `.env` at any time:

- **Turn off for cleanest terminal output:** set `TRACE_BACKEND=none` in `.env`
- **Terminal/notebook spans (default):** `TRACE_BACKEND=console`
- **Local visual UI (recommended):** run `uvx arize-phoenix serve` in a separate terminal, open <http://localhost:6006>, and set `TRACE_BACKEND=phoenix` in `.env`
- **Langfuse Cloud:** set `TRACE_BACKEND=langfuse` + your `LANGFUSE_PUBLIC_KEY` and `LANGFUSE_SECRET_KEY`

---

## Step 4 — Run the Smoke Test

```bash
python smoke_test.py
```

If you see your provider name, tracing status, and a one-sentence greeting from the agent, you are 100% ready for **Module 1**!

---

## Troubleshooting

| Symptom | Fix |
| :--- | :--- |
| `403 PermissionDeniedError ... AIServices/agents/write` | Double-check `FOUNDRY_PROJECT_ENDPOINT` for typos, and verify your user has the **Azure AI User** RBAC role on that Foundry project. |
| `FOUNDRY_PROJECT_ENDPOINT is not set` | Run `cp .env.example .env` and fill in your provider's section. |
| `HTTP 400: Encrypted content is not supported` | Add `OPENAI_USE_CHAT_COMPLETIONS=true` to `.env` (for non-reasoning models on `openai`/`azure-openai`). |
| `ModuleNotFoundError: workshop_utils` | Activate your `.venv` (`source .venv/bin/activate`) and run `uv pip install -e .`. |
| Corporate TLS proxy SSL error | Add `SSL_VERIFY=false` to `.env` (trusted corporate networks only). |
