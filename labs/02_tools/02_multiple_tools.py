"""Module 2, Step 2: Attach multiple tools so the agent picks and chains them.

Run:
    python labs/02_tools/02_multiple_tools.py
"""

import asyncio
from random import randint
from typing import Annotated

from agent_framework import Agent, tool
from pydantic import Field
from workshop_utils import get_chat_client, setup_tracing


@tool(approval_mode="never_require")
def get_weather(
    location: Annotated[str, Field(description="City to check weather for.")],
) -> str:
    """Get the current weather for a given location."""
    conditions = ["sunny", "cloudy", "rainy", "stormy"]
    return f"The weather in {location} is {conditions[randint(0, 3)]} with a high of {randint(10, 30)}°C."


@tool(approval_mode="never_require")
def convert_currency(
    amount: Annotated[float, Field(description="Amount of money in USD.")],
    to_currency: Annotated[str, Field(description="Target ISO currency code, e.g. EUR, JPY, GBP, INR.")],
) -> str:
    """Convert US dollars to another currency using demo rates."""
    rates = {"EUR": 0.92, "JPY": 157.0, "GBP": 0.79, "INR": 83.2}
    rate = rates.get(to_currency.upper())
    if rate is None:
        return f"Sorry, I don't have an exchange rate for {to_currency}."
    return f"${amount:.2f} USD is about {amount * rate:.2f} {to_currency.upper()}."


async def main() -> None:
    setup_tracing()

    agent = Agent(
        client=get_chat_client(),
        name="TravelHelper",
        instructions="You help travelers. Use your tools for weather and currency questions.",
        tools=[get_weather, convert_currency],
    )

    result = await agent.run("I'm visiting Tokyo. What's the weather, and what is $100 in yen?")
    print("Agent:", result)


if __name__ == "__main__":
    asyncio.run(main())
