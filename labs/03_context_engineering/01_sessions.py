"""Module 3, Step 1: Compare stateless calls vs. multi-turn AgentSession.

Run:
    python labs/03_context_engineering/01_sessions.py
"""

import asyncio

from agent_framework import Agent
from workshop_utils import get_chat_client, setup_tracing


async def main() -> None:
    setup_tracing()
    client = get_chat_client()

    print("=== 1. Stateless agent (no session) ===")
    forgetful = Agent(
        client=client,
        name="Forgetful",
        instructions="You are a friendly assistant. Keep answers brief.",
    )
    print("Turn 1:", await forgetful.run("My name is Alice and I love hiking."))
    print("Turn 2:", await forgetful.run("What's my name and favourite hobby?"))

    print("\n=== 2. Stateful agent (with AgentSession) ===")
    chat_agent = Agent(
        client=client,
        name="ConversationAgent",
        instructions="You are a friendly assistant. Keep answers brief.",
    )
    session = chat_agent.create_session()
    print("Turn 1:", await chat_agent.run("My name is Alice and I love hiking.", session=session))
    print("Turn 2:", await chat_agent.run("What's my name and favourite hobby?", session=session))


if __name__ == "__main__":
    asyncio.run(main())
