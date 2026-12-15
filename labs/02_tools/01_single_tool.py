"""Module 2, Step 1: Give an agent a single Python function tool.

Run:
    python labs/02_tools/01_single_tool.py
"""

import asyncio
from random import randint
from typing import Annotated

from agent_framework import Agent, tool
from pydantic import Field
from workshop_utils import get_chat_client, setup_tracing


@tool(approval_mode="never_require")
def get_weather(
    location: Annotated[str, Field(description="The city or location to get weather for.")],
) -> str:
    """Get the current weather for a given location."""
    conditions = ["sunny", "cloudy", "rainy", "stormy"]
    return f"The weather in {location} is {conditions[randint(0, 3)]} with a high of {randint(10, 30)}°C."


async def main() -> None:
    setup_tracing()
    print("Tool registered:", get_weather.name)

    agent = Agent(
        client=get_chat_client(),
        name="WeatherAgent",
        instructions="You are a helpful weather agent. Always use get_weather to answer weather questions.",
        tools=[get_weather],
    )

    result = await agent.run("What's the weather like in Seattle?")
    print("Agent:", result)


if __name__ == "__main__":
    asyncio.run(main())
