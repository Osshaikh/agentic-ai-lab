"""Module 7, Step 3: Wrap an agent run in your own custom OpenTelemetry scenario span.

Run (with console spans or Phoenix):
    TRACE_BACKEND=console python labs/07_operationalize/03_custom_tracing_span.py
"""

import asyncio
from contextlib import nullcontext
from random import randint
from typing import Annotated

from agent_framework import Agent, tool
from pydantic import Field
from workshop_utils import get_chat_client, setup_tracing


@tool(approval_mode="never_require")
def get_weather(location: Annotated[str, Field(description="City name.")]) -> str:
    """Get the weather for a given location."""
    conditions = ["sunny", "cloudy", "rainy", "stormy"]
    return f"The weather in {location} is {conditions[randint(0, 3)]} with a high of {randint(10, 30)}°C."


async def main() -> None:
    trace_backend = setup_tracing()

    scenario_span = nullcontext()
    if trace_backend != "none":
        from agent_framework.observability import get_tracer
        from opentelemetry.trace import SpanKind

        scenario_span = get_tracer().start_as_current_span(
            "Scenario: trip planning",
            kind=SpanKind.CLIENT,
        )

    traced_agent = Agent(
        client=get_chat_client(),
        name="TracedAgent",
        instructions="You are concise. Use get_weather when asked about weather.",
        tools=[get_weather],
    )

    # Your custom span becomes the parent of the agent + model + tool spans.
    with scenario_span:
        answer = await traced_agent.run(
            "What's the weather in Kyoto, and name one interesting fact about the city."
        )
    print("Answer:", answer)


if __name__ == "__main__":
    asyncio.run(main())
