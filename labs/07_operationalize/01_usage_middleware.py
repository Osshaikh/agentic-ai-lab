"""Module 7, Step 1: Log token usage (including reasoning tokens) via @chat_middleware.

Run:
    python labs/07_operationalize/01_usage_middleware.py
"""

import asyncio
from collections.abc import Awaitable, Callable
from random import randint
from typing import Annotated

from agent_framework import Agent, ChatContext, ChatResponse, chat_middleware, tool
from pydantic import Field
from workshop_utils import get_chat_client, setup_tracing


@chat_middleware
async def print_usage(context: ChatContext, call_next: Callable[[], Awaitable[None]]) -> None:
    await call_next()  # execute the model call
    response = context.result
    if isinstance(response, ChatResponse) and response.usage_details:
        print(f"   [usage] {response.usage_details}")


@tool(approval_mode="never_require")
def get_weather(location: Annotated[str, Field(description="City name.")]) -> str:
    """Get the weather for a given location."""
    conditions = ["sunny", "cloudy", "rainy", "stormy"]
    return f"The weather in {location} is {conditions[randint(0, 3)]} with a high of {randint(10, 30)}°C."


async def main() -> None:
    setup_tracing()

    agent = Agent(
        client=get_chat_client(),
        name="ObservedAgent",
        instructions="You are a weather assistant. Use get_weather, then summarize in one sentence.",
        tools=[get_weather],
        middleware=[print_usage],
    )

    answer = await agent.run("What's the weather in Seattle, and should I bring an umbrella?")
    print("Answer:", answer)


if __name__ == "__main__":
    asyncio.run(main())
