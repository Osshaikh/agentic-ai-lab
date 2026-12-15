"""Module 2, Step 3: Connect an agent to a live remote MCP server (Microsoft Learn).

Run:
    python labs/02_tools/03_mcp_server.py
"""

import asyncio

from agent_framework import Agent, MCPStreamableHTTPTool
from workshop_utils import get_chat_client, setup_tracing


async def main() -> None:
    setup_tracing()

    learn_mcp = MCPStreamableHTTPTool(
        name="microsoft_learn",
        url="https://learn.microsoft.com/api/mcp",
    )

    docs_agent = Agent(
        client=get_chat_client(),
        name="DocsAgent",
        instructions=(
            "You answer questions about Microsoft technologies. Always search the "
            "Microsoft Learn tools before answering, and cite the documentation URL. "
            "Keep answers to three sentences."
        ),
    )

    async with learn_mcp:
        print(f"[mcp] {len(learn_mcp.functions)} tools discovered:")
        for fn in learn_mcp.functions:
            first_line = (fn.description or "").strip().splitlines()[0]
            print(f"  - {fn.name}: {first_line[:68]}")

        print("\nAsking DocsAgent...")
        result = await docs_agent.run(
            "What is the agent harness in the Microsoft Agent Framework?",
            tools=learn_mcp,
        )
        print("\nAgent:", result)


if __name__ == "__main__":
    asyncio.run(main())
