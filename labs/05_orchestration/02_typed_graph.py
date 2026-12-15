"""Module 5, Step 2: Low-level typed workflow with custom Executor nodes (zero LLM calls).

Run:
    python labs/05_orchestration/02_typed_graph.py
"""

import asyncio
from typing_extensions import Never

from agent_framework import Executor, WorkflowBuilder, WorkflowContext, executor, handler


class UpperCase(Executor):
    def __init__(self, id: str) -> None:
        super().__init__(id=id)

    @handler
    async def to_upper(self, text: str, ctx: WorkflowContext[str]) -> None:
        await ctx.send_message(text.upper())


@executor(id="reverse")
async def reverse_text(text: str, ctx: WorkflowContext[Never, str]) -> None:
    await ctx.yield_output(text[::-1])


async def main() -> None:
    upper = UpperCase(id="upper")
    graph = (
        WorkflowBuilder(start_executor=upper, output_from="all")
        .add_edge(upper, reverse_text)
        .build()
    )

    events = await graph.run("hello world")
    print("output:", events.get_outputs())
    print("state :", events.get_final_state())


if __name__ == "__main__":
    asyncio.run(main())
