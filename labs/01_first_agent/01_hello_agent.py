"""Module 1, Step 1: Create and run your first AI agent (non-streaming).

Run:
    python labs/01_first_agent/01_hello_agent.py
"""

import asyncio

from agent_framework import Agent
from workshop_utils import current_provider, get_chat_client, setup_tracing


async def main() -> None:
    # Optional tracing — controlled by TRACE_BACKEND in .env
    setup_tracing()

    print("Model provider:", current_provider())
    client = get_chat_client()
    print("Chat client   :", type(client).__name__)

    # An agent needs three things: a model client, a name, and instructions.
    agent = Agent(
        client=client,
        name="HelloAgent",
        instructions="You are a friendly assistant. Keep your answers brief.",
    )

    # Non-streaming run: waits for the complete answer, then returns it.
    result = await agent.run("What is the capital of France?")
    print("\nAgent:", result)


if __name__ == "__main__":
    asyncio.run(main())
