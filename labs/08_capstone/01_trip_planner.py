"""Module 8, Step 1: Complete TripPlanner capstone (Tools + Harness + Middleware + Tracing).

Run:
    python labs/08_capstone/01_trip_planner.py
"""

import asyncio
import warnings
from collections.abc import Awaitable, Callable
from random import randint
from typing import Annotated

warnings.filterwarnings("ignore")

from agent_framework import (
    ChatContext,
    ChatResponse,
    chat_middleware,
    create_harness_agent,
    set_agent_mode,
    tool,
)
from pydantic import Field
from workshop_utils import get_chat_client, setup_tracing


@tool(approval_mode="never_require")
def get_weather(location: Annotated[str, Field(description="City to check weather for.")]) -> str:
    """Get the current weather forecast for a given city."""
    conditions = ["sunny", "partly cloudy", "rainy"]
    return f"The weather in {location} is {conditions[randint(0, 2)]} with a high of {randint(14, 26)}°C."


@tool(approval_mode="never_require")
def convert_currency(
    amount: Annotated[float, Field(description="Amount in USD.")],
    to_currency: Annotated[str, Field(description="ISO currency code, e.g. JPY, EUR.")],
) -> str:
    """Convert US dollars to another currency using demo rates."""
    rates = {"EUR": 0.92, "JPY": 157.0, "GBP": 0.79, "INR": 83.2}
    rate = rates.get(to_currency.upper())
    if rate is None:
        return f"No rate on file for {to_currency}."
    return f"${amount:.2f} USD is about {amount * rate:.0f} {to_currency.upper()}."


@chat_middleware
async def log_usage(context: ChatContext, call_next: Callable[[], Awaitable[None]]) -> None:
    await call_next()
    resp = context.result
    if isinstance(resp, ChatResponse) and resp.usage_details:
        u = resp.usage_details
        print(
            f"   [usage] in={u.get('input_token_count')} "
            f"out={u.get('output_token_count')} "
            f"reasoning={u.get('reasoning_output_token_count', 0)} "
            f"total={u.get('total_token_count')}"
        )


def build_trip_planner():
    return create_harness_agent(
        client=get_chat_client(),
        max_context_window_tokens=128_000,
        max_output_tokens=8_192,
        name="TripPlanner",
        description="Plans short city trips using weather and currency tools.",
        agent_instructions=(
            "You are a friendly, practical trip planner. "
            "Always call get_weather and convert_currency immediately without asking follow-up "
            "questions, then output a concise Day 1 / Day 2 itinerary including the weather "
            "forecast and converted currency amount in JPY (yen)."
        ),
        tools=[get_weather, convert_currency],
        disable_web_search=True,
        disable_file_memory=True,
        disable_todo=True,
        default_options={"store": False},
        middleware=[log_usage],
    )


async def main() -> None:
    setup_tracing()

    trip_agent = build_trip_planner()
    session = trip_agent.create_session()
    # Enter execute mode so reasoning models (GPT-6) invoke tools immediately.
    set_agent_mode(session, "execute")

    query = (
        "Plan a 2-day Tokyo trip for this weekend. "
        "Check Tokyo weather and tell me what $200 USD is in Japanese yen (JPY)."
    )
    print("Running TripPlanner...\n")
    result = await trip_agent.run(query, session=session)
    print("\n=== TripPlanner Itinerary ===")
    print(result)


if __name__ == "__main__":
    asyncio.run(main())
