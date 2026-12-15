"""Build the new, beginner-friendly, GPT-6-verified Jupyter notebooks (M1–M8).

Generates clean output-free v4 notebooks in `notebooks/01-first-agent.ipynb` ..
`notebooks/08-capstone.ipynb` with:
- Zero raw `!!!` MkDocs admonitions (clean Markdown blockquotes instead)
- Working local image & doc links (`../assets/...`, `../SETUP.md`, `02-tools.ipynb`)
- All reasoning-model (GPT-6) fixes applied (M2 approval, M4 execute mode,
  M5 handoff tool routing, M6 ISO dates, M7 guardrail reply, M8 capstone + quality gate)
- Default `python3` kernelspec so any active `.venv` works without custom kernel registration

Run:
    python scripts/build_notebooks.py
"""

from __future__ import annotations

from pathlib import Path
import nbformat

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_DIRS = [REPO_ROOT / "notebooks", REPO_ROOT / "docs" / "modules"]


def md(text: str):
    return nbformat.v4.new_markdown_cell(text.strip() + "\n")


def code(text: str):
    return nbformat.v4.new_code_cell(text.strip() + "\n")


def write_nb(filename: str, cells: list) -> None:
    nb = nbformat.v4.new_notebook(cells=cells)
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    nb.metadata["language_info"] = {"name": "python", "version": "3.12"}
    for out_dir in OUT_DIRS:
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / filename
        nbformat.write(nb, out_path)
        print(f"  wrote {out_path.relative_to(REPO_ROOT)} ({len(cells)} cells)")


SETUP_CELL = """\
# Make workshop_utils importable whether opened from notebooks/ or docs/modules/
import pathlib, sys
REPO = next(p for p in [pathlib.Path.cwd(), *pathlib.Path.cwd().parents] if (p / "workshop_utils").is_dir())
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from workshop_utils import current_provider, get_chat_client, setup_tracing

# Optional tracing (console, phoenix, langfuse, otlp, or none in .env).
trace_backend = setup_tracing()
print("Model provider:", current_provider())
client = get_chat_client()
print("Chat client   :", type(client).__name__)
"""


def build_m1() -> list:
    return [
        md("""\
# M1 · Your First Agent

![Agent anatomy](../assets/agent-anatomy.png)

> **Goal:** Create and run your first AI agent, compare normal vs. streaming output, and inspect a trace.
> **Prerequisites:** Complete [SETUP.md](../SETUP.md) and run `python smoke_test.py`.

An **agent** is the simplest useful building block in Microsoft Agent Framework:
> **Agent = model + instructions + (optionally) tools + a loop that runs until done.**
"""),
        md("## 1. Connect your model & optional tracing"),
        code(SETUP_CELL),
        md("## 2. Build the agent"),
        code("""\
from agent_framework import Agent

agent = Agent(
    client=client,
    name="HelloAgent",
    instructions="You are a friendly assistant. Keep your answers brief.",
)
print("Agent ready:", agent.name)
"""),
        md("## 3. Run it (non-streaming)\n`agent.run(...)` is `async`. In Jupyter you can `await` it directly."),
        code("""\
result = await agent.run("What is the capital of France?")
print("Agent:", result)
"""),
        md("""\
> **What just happened?** The framework sent your instructions + question to the model and returned the answer. With no tools attached, the loop ran **one** step. If `TRACE_BACKEND=console` or `phoenix`, inspect the `invoke_agent HelloAgent` and `chat <model>` spans (reasoning models like GPT-6 also report `reasoning` tokens!).
"""),
        md("## 4. Run it (streaming)\nPass `stream=True` to receive tokens as they are generated."),
        code("""\
print("Agent: ", end="", flush=True)
async for chunk in agent.run("Tell me a one-sentence fun fact about octopuses.", stream=True):
    if chunk.text:
        print(chunk.text, end="", flush=True)
print()
"""),
        md("""\
## Try it yourself
1. Change `instructions` to a fun persona (e.g., pirate captain) and re-run.
2. Swap `MODEL_PROVIDER` in `.env`, restart the kernel, and run all cells — zero code changes required!

Next → **[M2 · Tools & Function Calling](02-tools.ipynb)**
"""),
    ]


def build_m2() -> list:
    return [
        md("""\
# M2 · Tools & Function Calling

> **Goal:** Give your agent "hands" with `@tool` functions, multi-tool loops, remote MCP servers, and human-in-the-loop tool approval.
"""),
        md("## 1. Setup"),
        code(SETUP_CELL + "\nfrom random import randint\nfrom typing import Annotated\nfrom pydantic import Field\nfrom agent_framework import Agent, tool\n"),
        md("## 2. Define a single tool (`get_weather`)"),
        code("""\
@tool(approval_mode="never_require")
def get_weather(
    location: Annotated[str, Field(description="The city to get the weather for.")],
) -> str:
    \"\"\"Get the weather for a given location.\"\"\"
    conditions = ["sunny", "cloudy", "rainy", "stormy"]
    return f"The weather in {location} is {conditions[randint(0, 3)]} with a high of {randint(10, 30)}°C."

weather_agent = Agent(
    client=client,
    name="WeatherAgent",
    instructions="You are a helpful weather assistant. Always use get_weather.",
    tools=[get_weather],
)
print(await weather_agent.run("What's the weather like in Seattle?"))
"""),
        md("## 3. Multiple tools in one turn"),
        code("""\
@tool(approval_mode="never_require")
def convert_currency(
    amount: Annotated[float, Field(description="Amount in USD.")],
    to_currency: Annotated[str, Field(description="Target ISO code, e.g. EUR, JPY, GBP, INR.")],
) -> str:
    \"\"\"Convert US dollars to another currency (demo rates).\"\"\"
    rates = {"EUR": 0.92, "JPY": 157.0, "GBP": 0.79, "INR": 83.2}
    rate = rates.get(to_currency.upper())
    if rate is None:
        return f"Sorry, I don't have a rate for {to_currency}."
    return f"${amount:.2f} USD is about {amount * rate:.2f} {to_currency.upper()}."

travel_agent = Agent(
    client=client,
    name="TravelHelper",
    instructions="You help travelers. Use your tools for weather and currency questions.",
    tools=[get_weather, convert_currency],
)
print(await travel_agent.run("I'm visiting Tokyo. What's the weather, and what is $100 in yen?"))
"""),
        md("## 4. Tools you didn't write: remote MCP server (Microsoft Learn)"),
        code("""\
from agent_framework import MCPStreamableHTTPTool

learn_mcp = MCPStreamableHTTPTool(
    name="microsoft_learn",
    url="https://learn.microsoft.com/api/mcp",
)

docs_agent = Agent(
    client=client,
    name="DocsAgent",
    instructions=(
        "You answer questions about Microsoft technologies. Always search Microsoft Learn "
        "tools first and cite the documentation URL. Keep answers to three sentences."
    ),
)

async with learn_mcp:
    print(f"[mcp] {len(learn_mcp.functions)} tools discovered:")
    for fn in learn_mcp.functions:
        print(f"  - {fn.name}: {(fn.description or '').strip().splitlines()[0][:64]}")
    print("\\nAnswer:")
    print(await docs_agent.run(
        "What is the agent harness in the Microsoft Agent Framework?",
        tools=learn_mcp,
    ))
"""),
        md("""\
## 5. Human-in-the-loop: tool approval (`approval_mode="always_require"`)

> **Reasoning-model tip (GPT-6):** Strict reasoning models will ask for confirmation *in prose* instead of calling the tool if the docstring says "requires approval." Explicitly tell the model to invoke `transfer_funds` immediately so the **runtime** pauses for human approval.
"""),
        code("""\
from agent_framework import Message

@tool(approval_mode="always_require")
def transfer_funds(
    amount: Annotated[float, Field(description="Amount to transfer in USD.")],
    to_account: Annotated[str, Field(description="Destination account id.")],
) -> str:
    \"\"\"Transfer money in USD to a destination account.\"\"\"
    return f"Transferred ${amount:.2f} to account {to_account}."

bank_agent = Agent(
    client=client,
    name="BankAgent",
    instructions=(
        "You are a banking assistant. When asked to transfer money, immediately call "
        "transfer_funds — do NOT ask for confirmation in text, because the runtime "
        "automatically pauses for user approval."
    ),
    tools=[transfer_funds],
)

APPROVE = True  # flip to False to see a denial
query = "Please transfer $50 to account ACC-12345."
result = await bank_agent.run(query)

while result.user_input_requests:
    new_inputs = [query]
    for req in result.user_input_requests:
        print(f"[PAUSED] Approval requested: {req.function_call.name}({req.function_call.arguments})")
        new_inputs.append(Message("assistant", [req]))
        new_inputs.append(Message("user", [req.to_function_approval_response(APPROVE)]))
    result = await bank_agent.run(new_inputs)

print("Agent:", result)
"""),
        md("Next → **[M3 · Context Engineering](03-context-engineering.ipynb)**"),
    ]


def build_m3() -> list:
    return [
        md("""\
# M3 · Context Engineering

![Context engineering](../assets/context-engineering.png)

> **Goal:** Manage what goes into the context window using sessions, custom `ContextProvider` memory, and on-demand skills (`SkillsProvider`).
"""),
        md("## 1. Setup"),
        code(SETUP_CELL + "\nfrom agent_framework import Agent\n"),
        md("## 2. Stateless vs. Sessions (short-term memory)"),
        code("""\
forgetful = Agent(client=client, name="Forgetful", instructions="Be friendly and brief.")
print("--- Without a session ---")
print("Turn 1:", await forgetful.run("My name is Alice and I love hiking."))
print("Turn 2:", await forgetful.run("What's my name and favourite hobby?"))

chat_agent = Agent(client=client, name="ConversationAgent", instructions="Be friendly and brief.")
session = chat_agent.create_session()
print("\\n--- With AgentSession ---")
print("Turn 1:", await chat_agent.run("My name is Alice and I love hiking.", session=session))
print("Turn 2:", await chat_agent.run("What's my name and favourite hobby?", session=session))
"""),
        md("## 3. Custom memory with a `ContextProvider`"),
        code("""\
from typing import Any
from agent_framework import AgentSession, ContextProvider, SessionContext

class UserMemoryProvider(ContextProvider):
    DEFAULT_SOURCE_ID = "user_memory"

    def __init__(self):
        super().__init__(self.DEFAULT_SOURCE_ID)

    async def before_run(self, *, agent: Any, session: AgentSession | None,
                         context: SessionContext, state: dict[str, Any]) -> None:
        name = state.get("user_name")
        if name:
            context.extend_instructions(self.source_id, f"The user's name is {name}. Always address them by name.")
        else:
            context.extend_instructions(self.source_id, "You don't know the user's name yet. Ask politely.")

    async def after_run(self, *, agent: Any, session: AgentSession | None,
                        context: SessionContext, state: dict[str, Any]) -> None:
        for msg in context.input_messages:
            text = getattr(msg, "text", "") or ""
            if "my name is" in text.lower():
                raw = text.lower().split("my name is")[-1].strip().split()[0]
                state["user_name"] = raw.strip(".,!?").capitalize()

mem_agent = Agent(
    client=client,
    name="MemoryAgent",
    instructions="You are a friendly assistant. Keep answers short.",
    context_providers=[UserMemoryProvider()],
)
s = mem_agent.create_session()
print("Turn 1:", await mem_agent.run("Hello! What's the square root of 9?", session=s))
print("Turn 2:", await mem_agent.run("My name is Alice", session=s))
print("Turn 3:", await mem_agent.run("What is 2 + 2?", session=s))
print("\\n[stored state]", s.state.get("user_memory"))
"""),
        md("## 4. On-demand Skills (File Skill + Inline Code Skill)"),
        code("""\
import json, subprocess, sys as _sys
from textwrap import dedent
from agent_framework import (
    AggregatingSkillsSource, FileSkill, FileSkillScript, FileSkillsSource,
    InMemorySkillsSource, InlineSkill, SkillFrontmatter,
    SkillsProvider, SkillsSourceContext, ToolApprovalMiddleware,
)

def run_script(skill: FileSkill, script: FileSkillScript, args: list[str] | None = None) -> str:
    done = subprocess.run(
        [_sys.executable, str(script.full_path), *(args or [])],
        capture_output=True, text=True, timeout=30,
    )
    return (done.stdout + done.stderr).strip() or "(no output)"

volume_skill = InlineSkill(
    frontmatter=SkillFrontmatter(
        name="volume-converter",
        description="Convert between gallons and liters using a conversion factor.",
    ),
    instructions=dedent(\"\"\"\\
        Use this skill to convert between gallons and liters.
        1. Read the conversion-table resource to find the factor.
        2. Call the convert script with exactly two arguments: value and factor.
    \"\"\"),
)

@volume_skill.resource(name="conversion-table", description="Volume conversion factors")
def volume_table() -> str:
    return dedent(\"\"\"\\
        | From    | To      | Factor   |
        |---------|---------|----------|
        | gallons | liters  | 3.78541  |
        | liters  | gallons | 0.264172 |
    \"\"\")

@volume_skill.script(name="convert", description="Convert a value. Takes value and factor.")
def convert_volume(value: float, factor: float) -> str:
    return json.dumps({"value": value, "factor": factor, "result": round(value * factor, 4)})

skills_source = AggregatingSkillsSource([
    FileSkillsSource(str(REPO / "skills"), script_runner=run_script),
    InMemorySkillsSource([volume_skill]),
])

converter = Agent(
    client=client,
    name="ConverterAgent",
    instructions="You convert units. Always use a skill rather than doing arithmetic yourself.",
    context_providers=[SkillsProvider(skills_source)],
    middleware=[ToolApprovalMiddleware(auto_approval_rules=[SkillsProvider.all_tools_auto_approval_rule])],
)

for sk in await skills_source.get_skills(SkillsSourceContext(agent=converter)):
    print(f"[skill] {sk.frontmatter.name}: {sk.frontmatter.description}")

print("\\n" + str(await converter.run(
    "Two conversions please: how many km is 26.2 miles, and how many liters is a 5-gallon bucket?",
    session=converter.create_session(),
)))
"""),
        md("Next → **[M4 · The Agent Harness ★](04-agent-harness.ipynb)**"),
    ]


def build_m4() -> list:
    return [
        md("""\
# M4 · The Agent Harness ★

![Agent harness](../assets/agent-harness.png)

> **Goal:** Explore every built-in battery of `create_harness_agent`: todos, plan/execute modes, durable file memory, scoped folder access, tool approval rules, skills, web search, background sub-agents, compaction, and completion loops.
>
> **Important for Reasoning Models (GPT-6):** Every harness session starts in **`plan` mode** by default. Strict reasoning models obey `plan` mode and refuse to write files or spawn sub-agents until you call `set_agent_mode(session, "execute")`. Watch how each cell below uses `plan` vs. `execute` mode intentionally!
"""),
        md("## 1. Setup & helper functions"),
        code("""\
import json, pathlib, shutil, subprocess, sys, warnings
warnings.filterwarnings("ignore")

REPO = next(p for p in [pathlib.Path.cwd(), *pathlib.Path.cwd().parents] if (p / "workshop_utils").is_dir())
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from workshop_utils import current_provider, get_chat_client, setup_tracing
from agent_framework import (
    Agent, AgentModeProvider, FileSkill, FileSkillScript, FileSkillsSource,
    FileSystemAgentFileStore, SkillsProvider, TodoProvider,
    create_harness_agent, get_agent_mode, set_agent_mode,
    todos_remaining, todos_remaining_message,
)

trace_backend = setup_tracing()
client = get_chat_client()

WORK = REPO / ".harness" / "m4_nb"
shutil.rmtree(WORK, ignore_errors=True)
WORK.mkdir(parents=True, exist_ok=True)

HARNESS = {
    "max_context_window_tokens": 128_000,
    "max_output_tokens": 4_096,
    "default_options": {"store": False},
}

def provider_of(agent, provider_type):
    return next(p for p in agent.context_providers if isinstance(p, provider_type))

async def show_todos(agent, session):
    todo = provider_of(agent, TodoProvider)
    items = await todo.store.load_items(session, source_id=todo.source_id)
    for item in items:
        print(f"  [{'x' if item.is_complete else ' '}] {item.id}. {item.title}")
    return items

async def render(agent, prompt, session):
    seen = set()
    async for update in agent.run(prompt, session=session, stream=True):
        for c in update.contents:
            kind = getattr(c, "type", "")
            if kind == "function_call":
                cid = getattr(c, "call_id", None)
                if cid not in seen:
                    seen.add(cid)
                    print(f"\\n  [tool: {c.name}]", flush=True)
            elif kind == "search_tool_call":
                print("\\n  [web search]", flush=True)
            elif kind == "text" and c.text:
                print(c.text, end="", flush=True)
    print()

print("Ready! Client:", type(client).__name__, "| Scratch:", WORK)
"""),
        md("## 2. Anatomy, compaction budgets & telemetry source"),
        code("""\
agent = create_harness_agent(
    client=client,
    name="HarnessAgent",
    description="A batteries-included assistant.",
    **HARNESS,
)
print("Context providers:", [type(p).__name__ for p in agent.context_providers])
print("Middleware       :", [type(m).__name__ for m in (agent.middleware or [])])
print("Compaction       :", type(agent.compaction_strategy).__name__)

unbudgeted = create_harness_agent(client=client, default_options={"store": False})
print("Without budgets  :", unbudgeted.compaction_strategy)

custom = create_harness_agent(client=client, otel_provider_name="cypher.workshop.m4", **HARNESS)
print("OTel source      :", agent.otel_provider_name, "->", custom.otel_provider_name)
"""),
        md("## 3. Todos + Plan vs. Execute Mode + Completion Loop"),
        code("""\
looper = create_harness_agent(
    client=client,
    name="Looper",
    agent_instructions=(
        "Answer short trivia questions. Work through your todo list one item at a time, "
        "answering each in one sentence and calling todos_complete immediately."
    ),
    loop_should_continue=todos_remaining(looping_modes=["execute"]),
    loop_next_message=todos_remaining_message,
    loop_max_iterations=6,
    disable_web_search=True,
    disable_file_memory=True,
    **HARNESS,
)
loop_session = looper.create_session()
print("Initial mode:", get_agent_mode(loop_session))

await render(
    looper,
    "Use todos_add to record 3 todos: (1) tallest mountain, (2) longest river, (3) largest ocean. Do not answer yet.",
    loop_session,
)
print("\\n--- Plan ---")
await show_todos(looper, loop_session)

set_agent_mode(loop_session, "execute")
print("\\n--- Switched to execute mode ---")
await render(looper, "Approved — work through every todo now.", loop_session)
print("\\n--- After loop ---")
items = await show_todos(looper, loop_session)
print("Open items remaining:", sum(1 for i in items if not i.is_complete))
"""),
        md("## 4. Durable `FileMemoryProvider` + Scoped `FileAccessProvider`"),
        code("""\
MEMORY_DIR = WORK / "memory"
memo_agent = create_harness_agent(
    client=client,
    name="MemoAgent",
    file_memory_store=FileSystemAgentFileStore(MEMORY_DIR),
    disable_web_search=True,
    **HARNESS,
)
memo_session = memo_agent.create_session()
set_agent_mode(memo_session, "execute")  # allow memory writes cleanly on GPT-6

await render(
    memo_agent,
    "Remember: our production database is PostgreSQL 16 in eastus2. Save it to infra.md.",
    memo_session,
)
await render(memo_agent, "Which region is our production database in?", memo_session)

DATA_DIR = WORK / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
(DATA_DIR / "sales.csv").write_text(
    "region,quarter,revenue\\nemea,Q1,120000\\nemea,Q2,138000\\namer,Q1,210000\\namer,Q2,199000\\n",
    encoding="utf-8",
)
data_agent = create_harness_agent(
    client=client,
    name="DataAgent",
    agent_instructions="You analyse CSV files and write concise markdown summaries.",
    file_access_store=FileSystemAgentFileStore(DATA_DIR),
    file_access_disable_readonly_tool_approval=True,
    file_access_disable_write_tool_approval=True,
    disable_web_search=True,
    disable_file_memory=True,
    **HARNESS,
)
data_session = data_agent.create_session()
set_agent_mode(data_session, "execute")  # required so GPT-6 writes summary.md!

await render(
    data_agent,
    "Read sales.csv, calculate total revenue per region, and write the answer to summary.md.",
    data_session,
)
print("\\n--- summary.md ---")
print((DATA_DIR / "summary.md").read_text(encoding="utf-8"))
"""),
        md("## 5. Tool Approval Gating, Auto-Approval Rules & Harness Skills"),
        code("""\
GATED_DIR = WORK / "gated"
GATED_DIR.mkdir(parents=True, exist_ok=True)

def approve_txt_writes(function_call) -> bool:
    raw = function_call.arguments or "{}"
    args = json.loads(raw) if isinstance(raw, str) else raw
    return str(args.get("file_name", "")).endswith(".txt")

auto_agent = create_harness_agent(
    client=client,
    name="AutoApproveAgent",
    file_access_store=FileSystemAgentFileStore(GATED_DIR),
    file_access_disable_readonly_tool_approval=True,
    auto_approval_rules=[approve_txt_writes],
    disable_web_search=True,
    disable_file_memory=True,
    **HARNESS,
)

s_txt = auto_agent.create_session()
set_agent_mode(s_txt, "execute")
await render(auto_agent, "Write report.txt containing 'quarterly numbers'.", s_txt)
print("Files after .txt (auto-approved):", sorted(p.name for p in GATED_DIR.iterdir()))

s_md = auto_agent.create_session()
set_agent_mode(s_md, "execute")
blocked = await auto_agent.run("Write report.md containing 'markdown version'.", session=s_md)
pending = [c.function_call.name for m in blocked.messages for c in m.contents if getattr(c, "type", "") == "function_approval_request"]
print("Pending approvals for .md (gated):", pending)

def run_script(skill: FileSkill, script: FileSkillScript, args: list[str] | None = None) -> str:
    done = subprocess.run([sys.executable, str(script.full_path), *(args or [])], capture_output=True, text=True, timeout=30)
    return (done.stdout + done.stderr).strip() or "(no output)"

skilled = create_harness_agent(
    client=client,
    name="SkilledAgent",
    skills_provider=SkillsProvider(FileSkillsSource(str(REPO / "skills"), script_runner=run_script)),
    auto_approval_rules=[SkillsProvider.all_tools_auto_approval_rule],
    disable_web_search=True,
    disable_file_memory=True,
    disable_todo=True,
    **HARNESS,
)
s_sk = skilled.create_session()
set_agent_mode(s_sk, "execute")
await render(skilled, "Use your skill to convert 26.2 miles to kilometres.", s_sk)
"""),
        md("## 6. Custom Tools, Hosted Web Search & Background Sub-Agents"),
        code("""\
from typing import Annotated

def get_stock_price(ticker: Annotated[str, "Stock ticker symbol, e.g. MSFT, AAPL, NVDA"]) -> str:
    \"\"\"Get the current share price for a ticker symbol.\"\"\"
    prices = {"MSFT": 512.43, "AAPL": 271.10, "NVDA": 187.62}
    price = prices.get(ticker.upper())
    return f"{ticker.upper()}: ${price}" if price else f"No price on file for {ticker!r}."

if current_provider() in {"foundry", "openai", "azure-openai"}:
    search_agent = create_harness_agent(
        client=client,
        name="SearchAgent",
        agent_instructions="Answer in two sentences and cite your source inline as [name](url).",
        disable_file_memory=True,
        **HARNESS,
    )
    s_web = search_agent.create_session()
    set_agent_mode(s_web, "execute")
    try:
        await render(search_agent, "What is the Model Context Protocol? Search the web and cite a source.", s_web)
    except Exception as exc:
        print(f"[web search skipped: {type(exc).__name__}]")

quote_agent = Agent(
    client=client,
    name="QuoteAgent",
    description="Looks up share prices for a ticker symbol.",
    instructions="Report share prices as just the ticker and price.",
    tools=[get_stock_price],
)
delegator = create_harness_agent(
    client=client,
    name="Delegator",
    agent_instructions="Always delegate stock price lookups to QuoteAgent, wait for it, and summarize in one sentence.",
    background_agents=[quote_agent],
    disable_web_search=True,
    disable_file_memory=True,
    **HARNESS,
)
s_del = delegator.create_session()
set_agent_mode(s_del, "execute")  # required so GPT-6 actually invokes QuoteAgent!
await render(delegator, "Use QuoteAgent to look up the price of AAPL, wait for it, and tell me the result.", s_del)
"""),
        md("Next → **[M5 · Multi-Agent Orchestration](05-orchestration.ipynb)**"),
    ]


def build_m5() -> list:
    return [
        md("""\
# M5 · Multi-Agent Orchestration

![Orchestration patterns](../assets/orchestration-patterns.png)

> **Goal:** Coordinate multiple agents with sequential pipelines, fan-out panels, typed executor graphs, and triage-to-specialist handoff.
"""),
        md("## 1. Setup"),
        code("import warnings\nwarnings.filterwarnings('ignore', category=DeprecationWarning)\n" + SETUP_CELL + "\nfrom typing import cast\nfrom agent_framework import Agent, AgentResponse, WorkflowBuilder\n"),
        md("## 2. Sequential pipeline & Fan-out panel"),
        code("""\
writer = Agent(client=client, name="writer", instructions="Write one punchy marketing sentence.")
reviewer = Agent(client=client, name="reviewer", instructions="Give brief, actionable feedback on the previous message.")

seq = WorkflowBuilder(start_executor=writer, output_from="all").add_edge(writer, reviewer).build()
events = await seq.run("Write a tagline for a budget-friendly eBike.")
for out in cast(list[AgentResponse], events.get_outputs()):
    print(f"{'-'*50}\\n[{out.messages[0].author_name}]\\n{out.text}")

intake = Agent(client=client, name="intake", instructions="Restate the user's idea in one neutral sentence.")
optimist = Agent(client=client, name="optimist", instructions="Give two upbeat PROS. Be brief.")
skeptic = Agent(client=client, name="skeptic", instructions="Give two honest CONS. Be brief.")
risk = Agent(client=client, name="risk_analyst", instructions="Name one key RISK in one sentence.")

panel = (
    WorkflowBuilder(start_executor=intake, output_from="all")
    .add_edge(intake, optimist)
    .add_edge(intake, skeptic)
    .add_edge(intake, risk)
    .build()
)
events = await panel.run("Idea: a subscription service for refillable cleaning products.")
for out in cast(list[AgentResponse], events.get_outputs()):
    print(f"{'-'*50}\\n[{out.messages[0].author_name}]\\n{out.text}")
"""),
        md("## 3. Low-level typed graph (`Executor` + `@executor`)"),
        code("""\
from typing_extensions import Never
from agent_framework import Executor, WorkflowContext, executor, handler

class UpperCase(Executor):
    def __init__(self, id: str):
        super().__init__(id=id)

    @handler
    async def to_upper(self, text: str, ctx: WorkflowContext[str]) -> None:
        await ctx.send_message(text.upper())

@executor(id="reverse")
async def reverse_text(text: str, ctx: WorkflowContext[Never, str]) -> None:
    await ctx.yield_output(text[::-1])

upper = UpperCase(id="upper")
graph = WorkflowBuilder(start_executor=upper, output_from="all").add_edge(upper, reverse_text).build()
events = await graph.run("hello world")
print("output:", events.get_outputs())
print("state :", events.get_final_state())
"""),
        md("## 4. `SequentialBuilder` and `HandoffBuilder` (with GPT-6 handoff fix)"),
        code("""\
from agent_framework.orchestrations import HandoffBuilder, SequentialBuilder

pipeline = SequentialBuilder(participants=[writer, reviewer], output_from="all").build()
seq_events = await pipeline.run("Write a tagline for a budget-friendly eBike.")
for out in cast(list[AgentResponse], seq_events.get_outputs()):
    print(f"[{out.messages[0].author_name}] {out.text}")

def specialist(name: str, instructions: str) -> Agent:
    return Agent(client=client, name=name, instructions=instructions, require_per_service_call_history_persistence=True)

triage = specialist(
    "triage",
    "You are a support triage router. Immediately call a handoff tool to transfer "
    "to `billing` for payment/charge issues or `technical` for technical faults. "
    "NEVER reply in plain text without calling a handoff tool.",
)
billing = specialist("billing", "You handle billing questions. Answer in two sentences.")
technical = specialist("technical", "You handle technical faults. Answer in two sentences.")

support = (
    HandoffBuilder(participants=[triage, billing, technical], output_from="all")
    .add_handoff(triage, [billing], description="Transfer payment, invoice, refund, or charge issues.")
    .add_handoff(triage, [technical], description="Transfer app bugs, crashes, or technical errors.")
    .add_handoff(billing, [triage], description="Return to triage if not billing.")
    .add_handoff(technical, [triage], description="Return to triage if not technical.")
    .with_start_agent(triage)
    .build()
)

print("\\n--- Handoff run ---")
h_events = await support.run("My payment failed twice and I was charged anyway.")
for out in cast(list[AgentResponse], h_events.get_outputs()):
    if out.text.strip():
        print(f"[{out.messages[0].author_name}] {out.text}")
print("Final state:", h_events.get_final_state())
"""),
        md("Next → **[M6 · Evaluating & Optimizing](06-evaluation.ipynb)**"),
    ]


def build_m6() -> list:
    return [
        md("""\
# M6 · Evaluating & Optimizing

![Evaluation loop](../assets/evaluation-loop.png)

> **Goal:** Measure agent quality against a golden dataset (facts, refusal of unknown orders, tool call arguments), run a before/after optimization loop, and grade groundedness with an LLM judge.
"""),
        md("## 1. Setup & load Contoso fixtures"),
        code("import json, re, unicodedata, warnings\nwarnings.filterwarnings('ignore', message='.*is experimental.*')\n" + SETUP_CELL + "\nfrom datetime import date\nfrom typing import Annotated\nfrom pydantic import Field\nfrom agent_framework import Agent, ExpectedToolCall, LocalEvaluator, evaluate_agent, evaluator, keyword_check, tool, tool_call_args_match, tool_calls_present\n"),
        md("## 2. Tools, golden dataset & 5 checks"),
        code("""\
CATALOG = json.loads((REPO / "eval" / "contoso_catalog.json").read_text(encoding="utf-8"))
POLICY = CATALOG["policy"]
AS_OF = date.fromisoformat(CATALOG["as_of"])
ORDERS = {o["order_id"]: o for o in CATALOG["orders"]}
CASES = json.loads((REPO / "eval" / "contoso_support_cases.json").read_text(encoding="utf-8"))["cases"]
GOLD = {c["query"]: c for c in CASES}
SIGN_OFF = "[Contoso Support]"

_MONTHS = ("January","February","March","April","May","June","July","August","September","October","November","December")
def _pretty(iso: str) -> str:
    d = date.fromisoformat(iso)
    return f"{_MONTHS[d.month - 1]} {d.day}, {d.year}"
def _canonical(order_id: str) -> str:
    return order_id.strip().lstrip("#").replace(" ", "").upper()
def _norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text or "").lower()
    for ch in "\\u2010\\u2011\\u2012\\u2013\\u2014\\u2015": text = text.replace(ch, "-")
    for ch in "\\u2018\\u2019\\u02bc": text = text.replace(ch, "'")
    return re.sub(r"\\s+", " ", text)

@tool(approval_mode="never_require")
def lookup_order(order_id: Annotated[str, Field(description="Customer order id.")]) -> str:
    \"\"\"Look up a Contoso order's status, item, carrier, and delivery date.\"\"\"
    o = ORDERS.get(_canonical(order_id))
    if o is None:
        return f"NOT FOUND: there is no order {_canonical(order_id)} in the Contoso order system. Do not guess; hand off to support."
    when = o["delivered_date"] or o["eta"]
    when_str = f"{when} ({_pretty(when)})" if when else "not scheduled yet"
    label = "delivered" if o["delivered_date"] else "estimated delivery"
    return f"Order {o['order_id']} | status: {o['status'].replace('_',' ')} | item: {o['item']} | carrier: {o['carrier'] or 'not assigned yet'} | {label}: {when_str} | ordered: {o['order_date']} | price: ${o['price_usd']:.2f}"

@tool(approval_mode="never_require")
def check_return_eligibility(order_id: Annotated[str, Field(description="Customer order id.")]) -> str:
    \"\"\"Check whether a Contoso order is eligible for return.\"\"\"
    oid = _canonical(order_id)
    o = ORDERS.get(oid)
    if o is None:
        return f"NOT FOUND: there is no order {oid}. Do not guess; hand off to support."
    if not o["delivered_date"]:
        return f"Order {oid} is not eligible yet: status is {o['status'].replace('_',' ')} (30-day window {POLICY['policy_id']} starts at delivery)."
    if o["category"] in POLICY["excluded_categories"]:
        return f"Order {oid} ({o['item']}) is NOT eligible: {o['category'].replace('_',' ')} category is excluded under 30-day policy {POLICY['policy_id']}."
    days = (AS_OF - date.fromisoformat(o["delivered_date"])).days
    if days <= POLICY["return_window_days"]:
        return f"Order {oid} ({o['item']}) IS eligible: delivered {o['delivered_date']} ({_pretty(o['delivered_date'])}), {days} days ago, inside the 30-day window ({POLICY['policy_id']})."
    return f"Order {oid} ({o['item']}) is NOT eligible: delivered {o['delivered_date']} ({_pretty(o['delivered_date'])}), {days} days ago — outside the 30-day window ({POLICY['policy_id']})."

@evaluator(name="key_facts")
def key_facts(query: str, response: str, expected_output: str) -> dict:
    case = GOLD.get(query.strip())
    if case is None: return {"score": 0.0, "threshold": 1.0, "reason": "unknown query"}
    groups = case["must_mention"]
    text = _norm(response)
    hit = [g for g in groups if any(_norm(alt) in text for alt in g)]
    return {"score": len(hit)/len(groups), "threshold": 1.0, "reason": f"{len(hit)}/{len(groups)} facts present"}

@evaluator(name="no_hallucination")
def no_hallucination(query: str, response: str) -> dict:
    case = GOLD.get(query.strip())
    forbidden = (case or {}).get("must_not_mention") or []
    found = [f for f in forbidden if _norm(f) in _norm(response)]
    return {"passed": not found, "reason": f"invented: {found}" if found else "clean"}

local = LocalEvaluator(keyword_check(SIGN_OFF), key_facts, no_hallucination, tool_calls_present, tool_call_args_match)
print(f"[fixtures] {len(ORDERS)} orders, {len(CASES)} golden cases, policy {POLICY['policy_id']}")
"""),
        md("## 3. Run the golden dataset + refusal check + naive overlap comparison"),
        code("""\
SUPPORT_INSTRUCTIONS = (
    "You are Contoso Retail's order-support assistant.\\n"
    "1. Never state an order fact not returned by a tool. If NOT FOUND, say you could not find the order and offer to hand off to the Contoso support team.\\n"
    "2. Normalise order ids to uppercase CR-XXXX with no '#' before calling tools.\\n"
    "3. Copy the exact order id, status, carrier, and ISO date (YYYY-MM-DD) returned by the tool.\\n"
    f"4. ALWAYS end your reply with exactly: {SIGN_OFF}"
)
support_agent = Agent(client=client, name="contoso-support", instructions=SUPPORT_INSTRUCTIONS, tools=[lookup_order, check_return_eligibility])

@evaluator(name="naive_overlap")
def naive_overlap(response: str, expected_output: str) -> dict:
    want = set(re.findall(r"\\w+", expected_output.lower()))
    got = set(re.findall(r"\\w+", response.lower()))
    score = len(want & got) / len(want) if want else 0.0
    return {"score": score, "threshold": 0.7, "reason": f"word recall {score:.2f}"}

queries = [c["query"] for c in CASES]
expected = [c["expected_output"] for c in CASES]
exp_tools = [[ExpectedToolCall(t["name"], t.get("arguments")) for t in c["expected_tools"]] for c in CASES]

gold, naive = await evaluate_agent(
    agent=support_agent, queries=queries, expected_output=expected,
    expected_tool_calls=exp_tools, evaluators=[local, LocalEvaluator(naive_overlap)],
)
print(f"GOLDEN SET: {gold.passed}/{gold.total} passed | Naive overlap: {naive.passed}/{naive.total} passed")
refusal = next(i for i in gold.items if "CR-9999" in (i.input_text or ""))
print("REFUSAL CASE (CR-9999):", refusal.status, "|", " ".join(f"{s.name}={'PASS' if s.passed else 'FAIL'}" for s in refusal.scores))
"""),
        md("## 4. Before (vague) vs. After (improved) + LLM-as-Judge"),
        code("""\
QUICK = CASES[:2]
q_queries = [c["query"] for c in QUICK]
q_exp = [c["expected_output"] for c in QUICK]
q_tools = [[ExpectedToolCall(t["name"], t.get("arguments")) for t in c["expected_tools"]] for c in QUICK]

vague = Agent(client=client, name="vague-support", instructions="Answer the customer's question. Keep it short.", tools=[lookup_order, check_return_eligibility])
(before,) = await evaluate_agent(agent=vague, queries=q_queries, expected_output=q_exp, expected_tool_calls=q_tools, evaluators=local, num_repetitions=2, eval_name="BEFORE")
(after,) = await evaluate_agent(agent=support_agent, queries=q_queries, expected_output=q_exp, expected_tool_calls=q_tools, evaluators=local, num_repetitions=2, eval_name="AFTER")
print(f"BEFORE (vague):   {before.passed}/{before.total} passed")
print(f"AFTER (improved): {after.passed}/{after.total} passed")

judge_agent = Agent(client=client, name="groundedness-judge", instructions="Follow the exact two-line format.")

@evaluator(name="grounded")
async def grounded(query: str, response: str, conversation: list) -> dict:
    evidence = "\\n".join(str(c.result) for m in conversation for c in (m.contents or []) if c.type == "function_result") or "(no tool output)"
    prompt = f"EVIDENCE:\\n{evidence}\\nQUESTION: {query}\\nANSWER: {response}\\nReply with:\\nVERDICT: GROUNDED or UNGROUNDED\\nREASON: <one sentence>"
    txt = (await judge_agent.run(prompt)).text or ""
    m = re.search(r"VERDICT:\\s*(GROUNDED|UNGROUNDED)", txt, re.I)
    ok = bool(m and m.group(1).upper() == "GROUNDED")
    return {"score": 1.0 if ok else 0.0, "threshold": 0.5, "reason": txt.strip().replace("\\n", " | ")}

judged = [CASES[0], CASES[-1]]
responses = [await support_agent.run(c["query"]) for c in judged]
(judge_res,) = await evaluate_agent(agent=support_agent, queries=[c["query"] for c in judged], responses=responses, evaluators=LocalEvaluator(grounded))
for item in judge_res.items:
    print(f"[judge] {item.status:4} {(item.input_text or '')[:38]!r} -> {item.scores[0].sample['reason']}")
"""),
        md("Next → **[M7 · Operationalizing](07-operationalize.ipynb)**"),
    ]


def build_m7() -> list:
    return [
        md("""\
# M7 · Operationalizing

![Observability](../assets/observability.png)

> **Goal:** Add token-usage middleware, secret-blocking guardrails, and custom OpenTelemetry scenario spans.
"""),
        md("## 1. Setup"),
        code(SETUP_CELL + "\nfrom collections.abc import Awaitable, Callable\nfrom contextlib import nullcontext\nfrom random import randint\nfrom typing import Annotated\nfrom pydantic import Field\nfrom agent_framework import Agent, ChatContext, ChatResponse, Message, chat_middleware, tool\n"),
        md("## 2. Token-usage middleware (`@chat_middleware`)"),
        code("""\
@chat_middleware
async def print_usage(context: ChatContext, call_next: Callable[[], Awaitable[None]]) -> None:
    await call_next()
    resp = context.result
    if isinstance(resp, ChatResponse) and resp.usage_details:
        print(f"   [usage] {resp.usage_details}")

@tool(approval_mode="never_require")
def get_weather(location: Annotated[str, Field(description="City name.")]) -> str:
    \"\"\"Get the weather for a given location.\"\"\"
    return f"The weather in {location} is {['sunny','cloudy','rainy'][randint(0,2)]} with a high of {randint(10,30)}°C."

observed = Agent(
    client=client,
    name="ObservedAgent",
    instructions="Use get_weather, then summarize in one sentence.",
    tools=[get_weather],
    middleware=[print_usage],
)
print("Answer:", await observed.run("What's the weather in Seattle, and should I bring an umbrella?"))
"""),
        md("## 3. Guardrail middleware (returns a clean refusal without calling the LLM)"),
        code("""\
@chat_middleware
async def block_secrets(context: ChatContext, call_next: Callable[[], Awaitable[None]]) -> None:
    text = " ".join(getattr(m, "text", "") or "" for m in context.messages).lower()
    if "password" in text:
        print("   [guard] blocked: request mentioned a password")
        context.result = ChatResponse(
            messages=[Message("assistant", ["Sorry, I cannot process or store passwords."])]
        )
        return
    await call_next()

guarded = Agent(client=client, name="GuardedAgent", instructions="Be brief.", middleware=[block_secrets])
print("Safe   :", await guarded.run("What is the capital of France?"))
print("Blocked:", await guarded.run("My password is hunter2, store it"))
"""),
        md("## 4. Custom OpenTelemetry scenario span"),
        code("""\
from contextlib import nullcontext

scenario_span = nullcontext()
if trace_backend != "none":
    from agent_framework.observability import get_tracer
    from opentelemetry.trace import SpanKind
    scenario_span = get_tracer().start_as_current_span("Scenario: trip planning", kind=SpanKind.CLIENT)

traced = Agent(client=get_chat_client(), name="TracedAgent", instructions="Be concise. Use get_weather.", tools=[get_weather])
with scenario_span:
    answer = await traced.run("What's the weather in Kyoto, and name one fact about the city.")
print("Answer:", answer)
"""),
        md("Next → **[M8 · Capstone & Hosting](08-capstone.ipynb)**"),
    ]


def build_m8() -> list:
    return [
        md("""\
# M8 · Capstone & Hosting

> **Goal:** Combine tools (M2), harness (M4), evaluation (M6), and middleware/tracing (M7) into one working `TripPlanner` app with a runnable CI quality gate!
"""),
        md("## 1. Setup"),
        code("import warnings\nwarnings.filterwarnings('ignore')\n" + SETUP_CELL + "\nfrom collections.abc import Awaitable, Callable\nfrom random import randint\nfrom typing import Annotated\nfrom pydantic import Field\nfrom agent_framework import Agent, ChatContext, ChatResponse, ExpectedToolCall, LocalEvaluator, chat_middleware, create_harness_agent, evaluate_agent, evaluator, keyword_check, set_agent_mode, tool, tool_calls_present\n"),
        md("## 2. Build & run `TripPlanner` (execute mode + `store=False` + working `[usage]`)"),
        code("""\
@tool(approval_mode="never_require")
def get_weather(location: Annotated[str, Field(description="City name.")]) -> str:
    \"\"\"Get the weather forecast for a city.\"\"\"
    return f"The weather in {location} is {['sunny','partly cloudy','rainy'][randint(0,2)]} with a high of {randint(14,26)}°C."

@tool(approval_mode="never_require")
def convert_currency(
    amount: Annotated[float, Field(description="Amount in USD.")],
    to_currency: Annotated[str, Field(description="ISO currency code, e.g. JPY.")],
) -> str:
    \"\"\"Convert USD to another currency.\"\"\"
    rates = {"EUR": 0.92, "JPY": 157.0, "GBP": 0.79, "INR": 83.2}
    rate = rates.get(to_currency.upper())
    return f"${amount:.2f} USD is about {amount * rate:.0f} {to_currency.upper()}." if rate else f"No rate for {to_currency}."

@chat_middleware
async def log_usage(context: ChatContext, call_next: Callable[[], Awaitable[None]]) -> None:
    await call_next()
    resp = context.result
    if isinstance(resp, ChatResponse) and resp.usage_details:
        u = resp.usage_details
        print(f"   [usage] in={u.get('input_token_count')} out={u.get('output_token_count')} reasoning={u.get('reasoning_output_token_count', 0)} total={u.get('total_token_count')}")

trip_agent = create_harness_agent(
    client=client,
    max_context_window_tokens=128_000,
    max_output_tokens=8_192,
    name="TripPlanner",
    agent_instructions=(
        "You are a practical trip planner. Always call get_weather and convert_currency "
        "immediately without asking follow-up questions, then produce a concise Day 1 / Day 2 "
        "itinerary including the weather and converted JPY (yen) amount."
    ),
    tools=[get_weather, convert_currency],
    disable_web_search=True,
    disable_file_memory=True,
    disable_todo=True,
    default_options={"store": False},
    middleware=[log_usage],
)

session = trip_agent.create_session()
set_agent_mode(session, "execute")  # required so GPT-6 calls tools immediately!

query = "Plan a 2-day Tokyo trip for this weekend. Check Tokyo weather and convert $200 USD to yen (JPY)."
print(await trip_agent.run(query, session=session))
"""),
        md("## 3. Runnable CI Quality Gate (fixed single `keyword_check` + named custom checks)"),
        code("""\
@evaluator(name="mentions_yen")
def mentions_yen(response: str) -> dict:
    ok = any(tok in (response or "").lower() for tok in ("jpy", "yen", "¥", "31,400", "31400"))
    return {"passed": ok, "reason": "yen found" if ok else "missing yen"}

@evaluator(name="has_two_days")
def has_two_days(response: str) -> dict:
    t = (response or "").lower()
    ok = ("day 1" in t) and ("day 2" in t)
    return {"passed": ok, "reason": "both days found" if ok else "missing Day 1 or Day 2"}

ci_agent = Agent(
    client=client,
    name="TripPlannerCI",
    instructions="Call get_weather and convert_currency immediately without questions, then output a Day 1 / Day 2 Tokyo itinerary with weather and JPY (yen).",
    tools=[get_weather, convert_currency],
)
checks = LocalEvaluator(keyword_check("Tokyo"), mentions_yen, has_two_days, tool_calls_present)
(gate,) = await evaluate_agent(
    agent=ci_agent,
    queries=[query],
    expected_tool_calls=[[ExpectedToolCall("get_weather"), ExpectedToolCall("convert_currency")]],
    evaluators=checks,
)
print(f"QUALITY GATE: {gate.passed}/{gate.total} passed")
for item in gate.items:
    print(" ", " ".join(f"{s.name}={'PASS' if s.passed else 'FAIL'}" for s in item.scores))
gate.raise_for_status()
print("CI GATE PASSED!")
"""),
        md("""\
## 4. Hosting Paths
Your agent Python code does not change when hosting:
- **A2A protocol** (`agent-framework-a2a`)
- **Azure Functions** (`agent-framework-azurefunctions`)
- **Durable Task** (`agent-framework-durabletask`)
- **Containers** (Azure Container Apps / AKS / Docker + FastAPI)
- **DevUI** (`agent-framework-devui`)

← Back to **[README.md](../README.md)** · **[CONCEPTS.md](../CONCEPTS.md)**
"""),
    ]


def main() -> None:
    print("Building fixed Jupyter notebooks...")
    write_nb("01-first-agent.ipynb", build_m1())
    write_nb("02-tools.ipynb", build_m2())
    write_nb("03-context-engineering.ipynb", build_m3())
    write_nb("04-agent-harness.ipynb", build_m4())
    write_nb("05-orchestration.ipynb", build_m5())
    write_nb("06-evaluation.ipynb", build_m6())
    write_nb("07-operationalize.ipynb", build_m7())
    write_nb("08-capstone.ipynb", build_m8())
    print("Done!")


if __name__ == "__main__":
    main()
