"""Module 4, Step 5: Custom tools, hosted web search, and background sub-agents.

Run:
    python labs/04_agent_harness/05_tools_search_and_subagents.py
"""

import asyncio
import warnings
from typing import Annotated

warnings.filterwarnings("ignore")

from agent_framework import Agent, create_harness_agent, set_agent_mode
from workshop_utils import current_provider, get_chat_client, setup_tracing

from _helpers import HARNESS, render


def get_stock_price(
    ticker: Annotated[str, "Stock ticker symbol, e.g. MSFT, AAPL, NVDA"],
) -> str:
    """Get the current share price for a ticker symbol."""
    prices = {"MSFT": 512.43, "AAPL": 271.10, "NVDA": 187.62}
    price = prices.get(ticker.upper())
    return f"{ticker.upper()}: ${price}" if price else f"No price on file for {ticker!r}."


async def main() -> None:
    setup_tracing()
    client = get_chat_client()

    # --- Part A: Your own tool alongside the harness batteries ----------------
    print("=== Part A: Custom tool inside a harness agent ===")
    finance_agent = create_harness_agent(
        client=client,
        name="FinanceAgent",
        agent_instructions="You are a concise personal finance assistant.",
        tools=[get_stock_price],
        disable_web_search=True,
        disable_file_memory=True,
        **HARNESS,
    )
    fin_session = finance_agent.create_session()
    set_agent_mode(fin_session, "execute")
    await render(
        finance_agent,
        "What would 10 shares each of MSFT and NVDA cost me in total?",
        fin_session,
    )

    # --- Part B: Hosted web search (Foundry / OpenAI Responses API) -----------
    print("\n=== Part B: Hosted web search ===")
    if current_provider() in {"foundry", "openai", "azure-openai"}:
        search_agent = create_harness_agent(
            client=client,
            name="SearchAgent",
            agent_instructions="Answer in two sentences and cite your source inline as [name](url).",
            disable_file_memory=True,
            **HARNESS,
        )
        search_session = search_agent.create_session()
        set_agent_mode(search_session, "execute")
        try:
            await render(
                search_agent,
                "What is the Model Context Protocol? Search the web and cite a source.",
                search_session,
            )
        except Exception as exc:
            print(f"  [skipped] Hosted web_search not enabled on this endpoint: {type(exc).__name__}")
    else:
        print(f"  [skipped] Provider {current_provider()!r} does not expose OpenAI hosted web_search.")

    # --- Part C: Background sub-agent delegation ------------------------------
    print("\n=== Part C: BackgroundAgentsProvider (delegate to QuoteAgent) ===")
    quote_agent = Agent(
        client=client,
        name="QuoteAgent",
        description="Looks up share prices for a ticker symbol.",
        instructions="You report share prices. Answer with just the ticker and price.",
        tools=[get_stock_price],
    )
    delegator = create_harness_agent(
        client=client,
        name="Delegator",
        agent_instructions=(
            "Always delegate stock price lookups to the QuoteAgent background agent, "
            "wait for its result, and report the answer in one sentence."
        ),
        background_agents=[quote_agent],
        disable_web_search=True,
        disable_file_memory=True,
        **HARNESS,
    )
    print("  providers:", [type(p).__name__ for p in delegator.context_providers])
    del_session = delegator.create_session()
    # CRITICAL for GPT-6: switch to execute mode so it actually launches QuoteAgent!
    set_agent_mode(del_session, "execute")
    await render(
        delegator,
        "Use the QuoteAgent background agent to look up the price of AAPL, wait for it, and tell me the result.",
        del_session,
    )


if __name__ == "__main__":
    asyncio.run(main())
