"""Shared helpers for Module 4 scripts."""

from pathlib import Path
from agent_framework import TodoProvider

REPO_ROOT = Path(__file__).resolve().parents[2]
WORK_ROOT = REPO_ROOT / ".harness" / "m4"

# Shared budgets & stateless storage option (avoids server-side history warnings
# and enables encrypted reasoning replay on GPT-6 / reasoning models).
HARNESS = {
    "max_context_window_tokens": 128_000,
    "max_output_tokens": 4_096,
    "default_options": {"store": False},
}


def provider_of(agent, provider_type):
    """Return a built-in context provider from a harness agent."""
    return next(p for p in agent.context_providers if isinstance(p, provider_type))


async def show_todos(agent, session):
    """Print and return all todos saved in the session."""
    todo = provider_of(agent, TodoProvider)
    items = await todo.store.load_items(session, source_id=todo.source_id)
    if not items:
        print("  (no todos yet)")
        return items
    for item in items:
        mark = "x" if item.is_complete else " "
        print(f"  [{mark}] {item.id}. {item.title}")
    return items


async def render(agent, prompt: str, session, *, show_tools: bool = True) -> None:
    """Stream one agent run and print tool calls + text clearly."""
    seen: set[str | None] = set()
    async for update in agent.run(prompt, session=session, stream=True):
        for content in update.contents:
            kind = getattr(content, "type", "")
            if kind == "function_call" and show_tools:
                call_id = getattr(content, "call_id", None)
                if call_id not in seen:
                    seen.add(call_id)
                    print(f"\n  [tool: {content.name}]", flush=True)
            elif kind == "search_tool_call" and show_tools:
                print("\n  [web search]", flush=True)
            elif kind == "text" and content.text:
                print(content.text, end="", flush=True)
    print()
