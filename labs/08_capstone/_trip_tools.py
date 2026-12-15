"""Shared tools for Module 8 Capstone scripts."""

from random import randint
from typing import Annotated

from agent_framework import tool
from pydantic import Field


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
