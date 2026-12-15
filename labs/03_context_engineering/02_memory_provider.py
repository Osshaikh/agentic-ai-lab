"""Module 3, Step 2: Build a custom ContextProvider to remember user facts.

Run:
    python labs/03_context_engineering/02_memory_provider.py
"""

import asyncio
from typing import Any

from agent_framework import Agent, AgentSession, ContextProvider, SessionContext
from workshop_utils import get_chat_client, setup_tracing


class UserMemoryProvider(ContextProvider):
    """Stores the user's name in session state and injects it before every turn."""

    DEFAULT_SOURCE_ID = "user_memory"

    def __init__(self) -> None:
        super().__init__(self.DEFAULT_SOURCE_ID)

    async def before_run(
        self,
        *,
        agent: Any,
        session: AgentSession | None,
        context: SessionContext,
        state: dict[str, Any],
    ) -> None:
        name = state.get("user_name")
        if name:
            context.extend_instructions(
                self.source_id,
                f"The user's name is {name}. Always address them by name.",
            )
        else:
            context.extend_instructions(
                self.source_id,
                "You don't know the user's name yet. Ask for it politely at the end of your reply.",
            )

    async def after_run(
        self,
        *,
        agent: Any,
        session: AgentSession | None,
        context: SessionContext,
        state: dict[str, Any],
    ) -> None:
        for msg in context.input_messages:
            text = getattr(msg, "text", "") or ""
            if "my name is" in text.lower():
                raw = text.lower().split("my name is")[-1].strip().split()[0]
                state["user_name"] = raw.strip(".,!?").capitalize()


async def main() -> None:
    setup_tracing()

    agent = Agent(
        client=get_chat_client(),
        name="MemoryAgent",
        instructions="You are a friendly assistant. Keep answers short.",
        context_providers=[UserMemoryProvider()],
    )

    session = agent.create_session()
    print("Turn 1:", await agent.run("Hello! What's the square root of 9?", session=session))
    print("Turn 2:", await agent.run("My name is Alice", session=session))
    print("Turn 3:", await agent.run("What is 2 + 2?", session=session))
    print("\n[stored state]", session.state.get("user_memory"))


if __name__ == "__main__":
    asyncio.run(main())
