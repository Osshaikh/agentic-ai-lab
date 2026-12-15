"""Module 8, Step 2: Runnable CI quality gate for the TripPlanner capstone.

Run:
    python labs/08_capstone/02_quality_gate.py
"""

import asyncio
import warnings

warnings.filterwarnings("ignore")

from agent_framework import (
    Agent,
    ExpectedToolCall,
    LocalEvaluator,
    evaluate_agent,
    evaluator,
    keyword_check,
    tool_calls_present,
)
from workshop_utils import get_chat_client, setup_tracing

from _trip_tools import convert_currency, get_weather


@evaluator(name="mentions_yen")
def mentions_yen(response: str) -> dict:
    """Verify the itinerary includes the converted yen amount (JPY / yen / ¥)."""
    text = (response or "").lower()
    ok = any(tok in text for tok in ("jpy", "yen", "¥", "31,400", "31400"))
    return {"passed": ok, "reason": "yen conversion found" if ok else "missing yen conversion"}


@evaluator(name="has_two_days")
def has_two_days(response: str) -> dict:
    """Verify both Day 1 and Day 2 appear in the plan."""
    text = (response or "").lower()
    ok = ("day 1" in text) and ("day 2" in text)
    return {"passed": ok, "reason": "Day 1 and Day 2 present" if ok else "missing Day 1 or Day 2"}


async def main() -> None:
    setup_tracing()

    # Wrap the same tools & instructions for fast deterministic CI gating.
    trip_agent = Agent(
        client=get_chat_client(),
        name="TripPlannerCI",
        instructions=(
            "You are a concise trip planner. Always call get_weather and convert_currency "
            "immediately without asking questions, then output a Day 1 / Day 2 itinerary "
            "mentioning Tokyo, the weather, and the converted amount in JPY (yen)."
        ),
        tools=[get_weather, convert_currency],
    )

    # Notice: use ONE keyword_check + distinct named @evaluator checks (avoiding
    # the duplicate keyword_check name collision from the original M8 snippet!).
    checks = LocalEvaluator(
        keyword_check("Tokyo"),
        mentions_yen,
        has_two_days,
        tool_calls_present,
    )

    query = "Plan a 2-day Tokyo trip for this weekend. Include Tokyo weather and $200 in yen."
    (result,) = await evaluate_agent(
        agent=trip_agent,
        queries=[query],
        expected_tool_calls=[[ExpectedToolCall("get_weather"), ExpectedToolCall("convert_currency")]],
        evaluators=checks,
        eval_name="TripPlannerGate",
    )

    print(f"QUALITY GATE: {result.passed}/{result.total} passed")
    for item in result.items:
        marks = " ".join(f"{s.name}={'PASS' if s.passed else 'FAIL'}" for s in item.scores)
        print(f"  [{item.status}] {marks}")

    # Exits non-zero in CI if any check fails!
    result.raise_for_status()
    print("\nCI GATE PASSED!")


if __name__ == "__main__":
    asyncio.run(main())
