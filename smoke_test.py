"""Setup Step 4: Quick smoke test to confirm your model provider and tracing work.

Run from the workshop root:
    python smoke_test.py
"""

import asyncio

from agent_framework import Agent
from workshop_utils import current_provider, get_chat_client, setup_tracing


async def main() -> None:
    print("=== Cypher Workshop Smoke Test ===")
    trace_backend = setup_tracing()
    print(f"Model provider : {current_provider()}")
    print(f"Trace backend  : {trace_backend}")

    client = get_chat_client()
    print(f"Chat client    : {type(client).__name__}")

    agent = Agent(
        client=client,
        name="SmokeTest",
        instructions="You are a friendly assistant. Keep your answer to one short sentence.",
    )
    reply = await agent.run("Say hello and name one useful thing an AI agent can do.")
    print(f"\nAgent says: {reply}")
    print("\nSUCCESS: Your environment is ready for Module 1!")


if __name__ == "__main__":
    asyncio.run(main())
