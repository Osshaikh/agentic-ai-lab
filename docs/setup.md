# Setup — do this before the workshop

The instructor runs the opening demo on their laptop; you only need to set up the
labs below. Your first notebook is **[M1 · Your First Agent](modules/01-first-agent.ipynb)**.

This takes about **15 minutes**. You'll install the workshop, pick a model
provider, and run a 3-line smoke test to confirm everything works.

!!! note "Why so little setup?"
    The whole workshop is **provider-agnostic**. You install a small, pinned set
    of packages once, choose a backend with a single environment variable, and
    every lab just works.

---

## 0. Prerequisites (Windows, macOS, Linux)

- **Git** — Windows: `winget install Git.Git` (or [git-scm.com](https://git-scm.com/downloads))
- **[`uv`](https://docs.astral.sh/uv/)** *(recommended — automatically downloads Python 3.12 on Windows if you don't have it!)*:
    - **Windows (PowerShell):**
      ```powershell
      powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
      ```
      *(Close and reopen PowerShell after installing `uv`.)*
    - **macOS / Linux:**
      ```bash
      curl -LsSf https://astral.sh/uv/install.sh | sh
      ```
- **Or plain Python 3.10–3.13** — Windows: `winget install Python.Python.3.12` (check *"Add python.exe to PATH"* if using the installer from python.org).

## 1. Get the code

```bash
git clone https://github.com/Osshaikh/agentic-ai-lab.git
cd agentic-ai-lab
```

## 2. Create an environment and install

We recommend [`uv`](https://docs.astral.sh/uv/) (fast, and auto-installs Python 3.12 on Windows), but plain `pip` works too.

=== "Windows (PowerShell) — uv (recommended)"

    ```powershell
    uv venv --python 3.12 .venv
    .\.venv\Scripts\Activate.ps1
    uv pip install -e ".[docs]"
    ```

    > **PowerShell says *"running scripts is disabled on this system"*?** Run this once, then retry `.\.venv\Scripts\Activate.ps1`:
    > ```powershell
    > Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
    > ```

=== "Windows (Command Prompt / CMD) — uv"

    ```bat
    uv venv --python 3.12 .venv
    .venv\Scripts\activate.bat
    uv pip install -e ".[docs]"
    ```

=== "macOS / Linux — uv"

    ```bash
    uv venv --python 3.12 .venv
    source .venv/bin/activate
    uv pip install -e ".[docs]"
    ```

=== "Windows (PowerShell) — pip"

    ```powershell
    py -3.12 -m venv .venv
    .\.venv\Scripts\Activate.ps1
    pip install -e ".[docs]"
    ```

=== "macOS / Linux — pip"

    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[docs]"
    ```

!!! warning "Use the pinned subpackages — don't install the `agent-framework` meta-package"
    This workshop pins each Agent Framework subpackage to an exact compatible version:
    core is on **1.13.0**, `foundry` on **1.10.4**, `openai` on **1.12.0**, and
    `orchestrations` on **1.0.2**. `openai==1.12.0` is required by `foundry==1.10.4`
    and supports reasoning models (like the GPT-6 series) out of the box. If you use a
    non-reasoning model like **gpt-4o** on `openai` or `azure-openai` and see an
    `Encrypted content is not supported` HTTP 400, set `OPENAI_USE_CHAT_COMPLETIONS=true`
    in `.env`. The `pyproject.toml` already configures these pins for you.

## 3. Register the Jupyter kernel

```bash
python -m ipykernel install --user --name agentic-ai-lab --display-name "Agentic AI Lab"
```

When you open a lab notebook (`docs/modules/01-first-agent.ipynb`), select the **Agentic AI Lab** kernel. *(The first run on a fresh `.venv` may take 5–15 seconds while Python compiles bytecode — wait for `Installed kernelspec agentic-ai-lab`.)*

!!! tip "Prefer plain Python without Jupyter?"
    This repo also includes a zero-Jupyter plain-Python version of every module under `labs/` (e.g., `python labs/01_first_agent/01_hello_agent.py`). Everything below applies to both tracks.

## 4. Pick your model provider

Copy the example env file and edit it:

=== "Windows (PowerShell)"

    ```powershell
    Copy-Item .env.example .env
    notepad .env
    ```

=== "Windows (Command Prompt / CMD)"

    ```bat
    copy .env.example .env
    notepad .env
    ```

=== "macOS / Linux"

    ```bash
    cp .env.example .env
    ```

Open `.env`, uncomment **ONE** of the three ready-made options below (or add another supported provider), and replace the `<...>` placeholders:

### Option 1 — Azure AI Foundry *(default in `.env.example`)*

- **Endpoint format:** `https://<resource-name>.services.ai.azure.com/api/projects/<project-name>`
- **URL path suffix:** `/api/projects/<project-name>`
- **Auth:** Paste `FOUNDRY_API_KEY`, **or** leave `FOUNDRY_API_KEY=""` and run `az login` (requires the **Azure AI User** RBAC role on the Foundry project).

```env
MODEL_PROVIDER=foundry
FOUNDRY_PROJECT_ENDPOINT="https://<your-resource-name>.services.ai.azure.com/api/projects/<your-project-name>"
FOUNDRY_API_KEY="<your-foundry-api-key>"
FOUNDRY_MODEL="gpt-6-luna"
```

### Option 2 — Azure OpenAI *(API key)*

- **Endpoint format:** `https://<resource-name>.openai.azure.com/` (or `https://<resource-name>.services.ai.azure.com/`)
- **URL path suffix:** Root resource URL ending with `/` **only** — do **not** append `/openai/deployments/...` or `/openai/v1/responses`.
- **API version:** Leave unset for GPT-6 / Responses API. *(For non-reasoning models like `gpt-4o`, add `OPENAI_USE_CHAT_COMPLETIONS=true` if you see HTTP 400.)*

```env
MODEL_PROVIDER=azure-openai
AZURE_OPENAI_ENDPOINT="https://<your-resource-name>.openai.azure.com/"
AZURE_OPENAI_API_KEY="<your-azure-openai-api-key>"
AZURE_OPENAI_MODEL="gpt-6-luna"
```

### Option 3 — OpenRouter *(OpenAI / Azure OpenAI models via OpenRouter)*

- **Endpoint format:** `https://openrouter.ai/api/v1`
- **URL path suffix:** `/api/v1` **only** — do **not** append `/chat/completions` (the SDK appends it automatically).

```env
MODEL_PROVIDER=openrouter
OPENROUTER_BASE_URL="https://openrouter.ai/api/v1"
OPENROUTER_API_KEY="sk-or-v1-<your-openrouter-api-key>"
OPENROUTER_MODEL="openai/gpt-4o-mini"
```

### Other supported providers

| `MODEL_PROVIDER` | What you need | Extra install |
|:--|:--|:--|
| `foundry` *(default)* | `FOUNDRY_PROJECT_ENDPOINT`, `FOUNDRY_MODEL` + `FOUNDRY_API_KEY` **or** `az login` | — (included) |
| `azure-openai` | `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_MODEL`, `AZURE_OPENAI_API_KEY` **or** `az login` | — (included) |
| `openrouter` | `OPENROUTER_BASE_URL`, `OPENROUTER_API_KEY`, `OPENROUTER_MODEL` | — (included) |
| `openai` | `OPENAI_API_KEY`, `OPENAI_CHAT_MODEL` | — (included) |
| `anthropic` | `ANTHROPIC_API_KEY`, `ANTHROPIC_CHAT_MODEL` | `uv pip install -e ".[anthropic]"` |
| `ollama` | Local [Ollama](https://ollama.com); `OLLAMA_MODEL` (no key!) | `uv pip install -e ".[ollama]"` |
| `bedrock` | `BEDROCK_REGION`, `BEDROCK_CHAT_MODEL`, AWS creds | `uv pip install -e ".[bedrock]"` |
| `gemini` | `GEMINI_API_KEY`, `GEMINI_MODEL` (OpenAI-compatible endpoint) | — (included) |

!!! info "About Gemini"
    Agent Framework has **no first-class Gemini client**. Gemini offers an
    OpenAI-compatible Chat Completions API, so `workshop_utils/clients.py` routes
    `MODEL_PROVIDER=gemini` through `OpenAIChatCompletionClient`.

### Azure auth (only if leaving `FOUNDRY_API_KEY` / `AZURE_OPENAI_API_KEY` blank)

```bash
az login
```

---

## 4b. (Optional) Pick a tracing backend

Tracing starts in **[Module 1](modules/01-first-agent.ipynb)** and is initialized
in every notebook, including when opened in a fresh kernel. One variable,
`TRACE_BACKEND`, decides where traces go. `.env.example` defaults to `phoenix`
(local UI at <http://localhost:6006>) so notebook outputs stay clean; switch to
`console` for inline spans without a server, or `none` to disable tracing.

Tracing is optional: setup failures print guidance and let the exercises continue.
If a remote collector is unavailable, export errors do not block agent execution.
After changing `.env`, restart the kernel and run all cells.

| `TRACE_BACKEND` | What it is | What you need |
|:--|:--|:--|
| `phoenix` *(default in `.env.example`)* | [Arize Phoenix](https://github.com/Arize-ai/phoenix) — open source, runs locally | `uvx arize-phoenix serve` |
| `console` | Spans print inline in the notebook | nothing |
| `langfuse` | [Langfuse](https://langfuse.com) Cloud or self-hosted | free account + API keys |
| `otlp` | Any other OTLP/HTTP collector (Jaeger, Aspire, Tempo…) | your own endpoint |
| `none` | Tracing disabled; all labs still run | nothing |

!!! tip "Run Phoenix out-of-process"
    Start it with `uvx arize-phoenix serve` (or Docker) rather than installing
    `arize-phoenix` into the workshop virtualenv — Phoenix pins its own
    OpenTelemetry versions and will fight this repo's pins. The UI is at
    <http://localhost:6006> and nothing leaves your machine.

---

## 5. Smoke test

`smoke_test.py` is **already included in the repo root**. Run it from the repo root
(with your `.venv` active) to verify both your model provider and tracing setup:

```bash
python smoke_test.py
```

A one-sentence greeting and `SUCCESS: Your environment is ready for Module 1!`
means you're ready. 🎉

??? bug "Troubleshooting"
    - **Windows PowerShell: `Activate.ps1 cannot be loaded because running scripts is disabled`** →
      run `Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned` once, then
      re-run `.\.venv\Scripts\Activate.ps1` (or use Command Prompt with `.venv\Scripts\activate.bat`).
    - **Windows: `uv` is not recognized after installing** → close and reopen PowerShell,
      or run `$env:Path = "$HOME\.local\bin;$env:Path"`.
    - **Windows: `python` opens the Microsoft Store** → use `uv venv --python 3.12 .venv`
      (it installs Python 3.12 automatically) or `py -3.12 -m venv .venv`.
    - **Windows Firewall prompt when starting Phoenix (`uvx arize-phoenix serve`)** →
      click **Allow** on private networks for local port `6006`, or set `TRACE_BACKEND=console` / `none`.
    - **`Model is required` / `endpoint must be provided`** → you haven't filled in
      your provider's variables in `.env`, or `MODEL_PROVIDER` doesn't match the
      section you uncommented.
    - **`ModuleNotFoundError: agent_framework.<provider>`** → install that provider's
      extra (see the table above).
    - **Azure auth / 403 `AIServices/agents/write` errors** → run `az login`, verify
      your `FOUNDRY_PROJECT_ENDPOINT` spelling, and confirm your account has the
      **Azure AI User** RBAC role on the project in the [Azure AI Foundry portal](https://ai.azure.com)
      — or set `FOUNDRY_API_KEY` / switch to `MODEL_PROVIDER=azure-openai` with an API key.
    - **HTTP 400 `Encrypted content is not supported`** → if using a non-reasoning model
      like `gpt-4o` on `openai` or `azure-openai`, add `OPENAI_USE_CHAT_COMPLETIONS=true` to `.env`.
    - **Ollama connection refused** → start Ollama and `ollama pull llama3.1:8b`.

---

You're set. → Read the **[Concepts](concepts.md)**, then start **[M1 · Your First Agent](modules/01-first-agent.ipynb)**.

The optional agenda application in Module 4 has [additional setup instructions](m4-agenda-setup.md).
