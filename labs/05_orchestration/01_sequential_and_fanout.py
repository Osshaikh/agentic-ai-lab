"""Module 5, Step 1: Sequential pipelines and fan-out panels with WorkflowBuilder.

Run:
    python labs/05_orchestration/01_sequential_and_fanout.py
"""

import asyncio
import warnings
from typing import cast

warnings.filterwarnings("ignore", category=DeprecationWarning)

from agent_framework import Agent, AgentResponse, WorkflowBuilder
from agent_framework.orchestrations import SequentialBuilder
from workshop_utils import get_chat_client, setup_tracing


def print_outputs(events) -> None:
    for output in cast(list[AgentResponse], events.get_outputs()):
        if output.text.strip():
            print("-" * 60)
            print(f"[{output.messages[0].author_name}]\n{output.text}")


async def main() -> None:
    setup_tracing()
    client = get_chat_client()

    writer = Agent(
        client=client,
        name="writer",
        instructions="You are a concise copywriter. Write one punchy marketing sentence for the prompt.",
    )
    reviewer = Agent(
        client=client,
        name="reviewer",
        instructions="You are a thoughtful reviewer. Give brief, actionable feedback on the previous message.",
    )

    print("=== 1. Sequential pipeline (WorkflowBuilder: writer -> reviewer) ===")
    seq = (
        WorkflowBuilder(start_executor=writer, output_from="all")
        .add_edge(writer, reviewer)
        .build()
    )
    events = await seq.run("Write a tagline for a budget-friendly eBike.")
    print_outputs(events)
    print("Final state:", events.get_final_state())

    print("\n=== 2. Fan-out panel (intake -> optimist + skeptic + risk_analyst) ===")
    intake = Agent(
        client=client,
        name="intake",
        instructions="Restate the user's idea in one neutral sentence so reviewers can react to it.",
    )
    optimist = Agent(client=client, name="optimist", instructions="Give two upbeat PROS. Be brief.")
    skeptic = Agent(client=client, name="skeptic", instructions="Give two honest CONS. Be brief.")
    risk = Agent(client=client, name="risk_analyst", instructions="Name one key RISK in one sentence.")

    panel = (
        WorkflowBuilder(start_executor=intake, output_from="all")
        .add_edge(intake, optimist)
        .add_edge(intake, skeptic)
        .add_edge(intake, risk)
        .build()
    )
    events = await panel.run("Idea: a subscription service for refillable cleaning products.")
    print_outputs(events)

    print("\n=== 3. Ready-made SequentialBuilder shortcut ===")
    pipeline = SequentialBuilder(participants=[writer, reviewer], output_from="all").build()
    events = await pipeline.run("Write a tagline for a budget-friendly eBike.")
    print_outputs(events)
    print("Final state:", events.get_final_state())


if __name__ == "__main__":
    asyncio.run(main())
