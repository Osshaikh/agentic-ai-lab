"""Module 5, Step 3: Route support tickets to specialists using HandoffBuilder.

Run:
    python labs/05_orchestration/03_handoff.py
"""

import asyncio
import warnings
from typing import cast

warnings.filterwarnings("ignore", category=DeprecationWarning)

from agent_framework import Agent, AgentResponse
from agent_framework.orchestrations import HandoffBuilder
from workshop_utils import get_chat_client, setup_tracing


async def main() -> None:
    setup_tracing()
    client = get_chat_client()

    def specialist(name: str, instructions: str) -> Agent:
        return Agent(
            client=client,
            name=name,
            instructions=instructions,
            require_per_service_call_history_persistence=True,  # required by HandoffBuilder
        )

    # IMPORTANT for reasoning models (like GPT-6):
    # Explicitly instruct triage to call a handoff tool immediately rather than
    # narrating "I am connecting you..." in plain text.
    triage = specialist(
        "triage",
        "You are a support triage router. Immediately call a handoff tool to transfer "
        "the customer to `billing` for payment/charge issues or `technical` for technical faults. "
        "NEVER answer in plain text without calling a handoff tool.",
    )
    billing = specialist("billing", "You handle billing questions. Answer in two sentences.")
    technical = specialist("technical", "You handle technical faults. Answer in two sentences.")

    support = (
        HandoffBuilder(participants=[triage, billing, technical], output_from="all")
        .add_handoff(triage, [billing], description="Transfer payment, invoice, refund, or charge issues.")
        .add_handoff(triage, [technical], description="Transfer app bugs, crashes, or technical errors.")
        .add_handoff(billing, [triage], description="Return to triage if the issue is not billing.")
        .add_handoff(technical, [triage], description="Return to triage if the issue is not technical.")
        .with_start_agent(triage)
        .build()
    )

    events = await support.run("My payment failed twice and I was charged anyway.")
    for output in cast(list[AgentResponse], events.get_outputs()):
        if output.text.strip():
            print(f"[{output.messages[0].author_name}] {output.text}")
    print("\nFinal state:", events.get_final_state())


if __name__ == "__main__":
    asyncio.run(main())
