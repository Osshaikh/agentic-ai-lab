"""Module 4, Step 2: Todos, Plan vs. Execute mode, and automatic completion loops.

Run:
    python labs/04_agent_harness/02_todos_and_modes.py
"""

import asyncio
import warnings

warnings.filterwarnings("ignore")

from agent_framework import (
    AgentModeProvider,
    create_harness_agent,
    get_agent_mode,
    set_agent_mode,
    todos_remaining,
    todos_remaining_message,
)
from workshop_utils import get_chat_client, setup_tracing

from _helpers import HARNESS, provider_of, render, show_todos


async def main() -> None:
    setup_tracing()

    looper = create_harness_agent(
        client=get_chat_client(),
        name="Looper",
        agent_instructions=(
            "You answer short trivia questions. Work through your todo list one item at a "
            "time, answering each in a single sentence, and call todos_complete for each "
            "item as soon as you have answered it."
        ),
        loop_should_continue=todos_remaining(looping_modes=["execute"]),
        loop_next_message=todos_remaining_message,
        loop_max_iterations=6,
        disable_web_search=True,
        disable_file_memory=True,
        **HARNESS,
    )

    session = looper.create_session()
    mode_provider = provider_of(looper, AgentModeProvider)
    print("Available modes :", list(mode_provider.available_modes))
    print("Starting mode   :", get_agent_mode(session))

    print("\n=== Phase 1: PLAN mode (create todos without doing the work) ===")
    await render(
        looper,
        "Use todos_add to record exactly three todos: "
        "(1) name the tallest mountain, (2) name the longest river, (3) name the largest ocean. "
        "Do not answer them yet.",
        session,
    )
    print("\n--- todos after planning ---")
    await show_todos(looper, session)

    print("\n=== Phase 2: EXECUTE mode (loop automatically until 0 todos remain) ===")
    set_agent_mode(session, "execute")
    print("Mode switched to:", get_agent_mode(session))
    await render(looper, "Approved — work through every todo now.", session)

    print("\n--- todos after execution loop ---")
    items = await show_todos(looper, session)
    print("Open items remaining:", sum(1 for i in items if not i.is_complete))


if __name__ == "__main__":
    asyncio.run(main())
