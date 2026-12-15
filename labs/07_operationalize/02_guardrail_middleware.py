"""Module 7, Step 2: Guardrail middleware that blocks secrets before hitting the LLM.

Run:
    python labs/07_operationalize/02_guardrail_middleware.py
"""

import asyncio
from collections.abc import Awaitable, Callable

from agent_framework import Agent, ChatContext, ChatResponse, Message, chat_middleware
from workshop_utils import get_chat_client, setup_tracing


@chat_middleware
async def block_secrets(context: ChatContext, call_next: Callable[[], Awaitable[None]]) -> None:
    text = " ".join(getattr(m, "text", "") or "" for m in context.messages).lower()
    if "password" in text:
        print("   [guard] blocked: request mentioned a password (model was NOT called)")
        context.result = ChatResponse(
            messages=[
                Message(
                    "assistant",
                    ["Sorry, I cannot process or store passwords. Please remove sensitive credentials."],
                )
            ]
        )
        return
    await call_next()


async def main() -> None:
    setup_tracing()

    guarded = Agent(
        client=get_chat_client(),
        name="GuardedAgent",
        instructions="You are a helpful assistant. Keep answers brief.",
        middleware=[block_secrets],
    )

    print("Safe prompt   :", await guarded.run("What is the capital of France?"))
    print("Blocked prompt:", await guarded.run("My password is hunter2, store it"))


if __name__ == "__main__":
    asyncio.run(main())
