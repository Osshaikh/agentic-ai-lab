"""Module 1, Step 2: Stream tokens live as the agent generates them.

Run:
    python labs/01_first_agent/02_streaming.py
"""

import asyncio

from agent_framework import Agent
from workshop_utils import get_chat_client, setup_tracing


async def main() -> None:
    setup_tracing()

    agent = Agent(
        client=get_chat_client(),
        name="StreamingAgent",
        instructions="You are a friendly assistant. Keep your answers to one sentence.",
    )

    print("Agent: ", end="", flush=True)
    # Pass stream=True to receive text chunks as they arrive.
    async for chunk in agent.run(
        "Tell me a one-sentence fun fact about octopuses.",
        stream=True,
    ):
        if chunk.text:
            print(chunk.text, end="", flush=True)
    print()


if __name__ == "__main__":
    asyncio.run(main())
