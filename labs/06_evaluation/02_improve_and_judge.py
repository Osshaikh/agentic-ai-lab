"""Module 6, Step 2: Close the optimization loop (Before vs. After) + LLM-as-Judge.

Run:
    python labs/06_evaluation/02_improve_and_judge.py
"""

import asyncio
import re
import warnings

warnings.filterwarnings("ignore", message=".*is experimental.*")

from agent_framework import Agent, LocalEvaluator, evaluate_agent, evaluator
from workshop_utils import get_chat_client, setup_tracing

from _contoso import (
    CASES,
    LOCAL_EVALUATOR,
    build_support_agent,
    check_return_eligibility,
    expected_tool_calls_for,
    lookup_order,
)

JUDGE_RUBRIC = """\
You are grading a customer-support answer for GROUNDEDNESS.

EVIDENCE - the only facts the agent was given:
{evidence}

CUSTOMER QUESTION:
{query}

AGENT ANSWER:
{response}

Grade GROUNDED only if every factual claim in the ANSWER (order status, carrier,
dates, prices, eligibility, policy terms) is stated in or directly entailed by the
EVIDENCE. Grade UNGROUNDED if the answer asserts any order fact absent from the
EVIDENCE, even if it sounds plausible.
Politeness, sign-offs and offers to escalate are not factual claims - ignore them.
If the EVIDENCE says NOT FOUND and the answer says it could not find the order,
that is GROUNDED.

Reply with exactly two lines and nothing else:
VERDICT: GROUNDED
REASON: <one sentence>
"""


async def main() -> None:
    setup_tracing()
    client = get_chat_client()

    # --- Part A: Before (vague) vs. After (improved) --------------------------
    quick = CASES[:2]  # two order-status cases, including sloppy '#cr-1044'
    queries = [c["query"] for c in quick]
    expected = [c["expected_output"] for c in quick]
    exp_tools = expected_tool_calls_for(quick)

    vague_agent = Agent(
        client=client,
        name="vague-support",
        instructions="Answer the customer's question. Keep it short.",
        tools=[lookup_order, check_return_eligibility],
    )
    improved_agent = build_support_agent(client)

    print("=== Part A: Before (vague) vs. After (improved) ===")
    (before,) = await evaluate_agent(
        agent=vague_agent,
        queries=queries,
        expected_output=expected,
        expected_tool_calls=exp_tools,
        evaluators=LOCAL_EVALUATOR,
        num_repetitions=2,
        eval_name="BEFORE",
    )
    (after,) = await evaluate_agent(
        agent=improved_agent,
        queries=queries,
        expected_output=expected,
        expected_tool_calls=exp_tools,
        evaluators=LOCAL_EVALUATOR,
        num_repetitions=2,
        eval_name="AFTER",
    )

    print(f"BEFORE (vague):   {before.passed}/{before.total} passed")
    print(f"AFTER (improved): {after.passed}/{after.total} passed\n")
    for label, res in (("BEFORE", before), ("AFTER", after)):
        for name, counts in res.per_evaluator.items():
            print(f"  {label:6} {name:22} {counts['passed']} passed / {counts['failed']} failed")

    # --- Part B: LLM-as-Judge for Groundedness --------------------------------
    print("\n=== Part B: LLM-as-Judge (Groundedness) ===")
    judge_agent = Agent(
        client=client,
        name="groundedness-judge",
        instructions="You are a strict evaluation judge. Follow the exact two-line format.",
    )

    @evaluator(name="grounded")
    async def grounded(query: str, response: str, conversation: list) -> dict:
        evidence = "\n".join(
            str(c.result)
            for m in conversation
            for c in (m.contents or [])
            if c.type == "function_result"
        ) or "(no tool output)"

        verdict_text = (
            await judge_agent.run(
                JUDGE_RUBRIC.format(evidence=evidence, query=query, response=response)
            )
        ).text or ""
        m = re.search(r"VERDICT:\s*(GROUNDED|UNGROUNDED)", verdict_text, re.I)
        if m is None:
            return {"score": 0.0, "threshold": 0.5, "reason": f"unparseable: {verdict_text[:100]!r}"}
        rm = re.search(r"REASON:\s*(.+)", verdict_text)
        reason = rm.group(1).strip() if rm else "(no reason)"
        return {
            "score": 1.0 if m.group(1).upper() == "GROUNDED" else 0.0,
            "threshold": 0.5,
            "reason": f"{m.group(1).upper()} - {reason}",
        }

    judged = [CASES[0], CASES[-1]]  # one normal answer, one refusal
    responses = [await improved_agent.run(c["query"]) for c in judged]
    (judge_res,) = await evaluate_agent(
        agent=improved_agent,
        queries=[c["query"] for c in judged],
        responses=responses,
        evaluators=LocalEvaluator(grounded),
    )
    for item in judge_res.items:
        print(f"  [judge] {item.status:4} {(item.input_text or '')[:42]!r}")
        print(f"          {item.scores[0].sample['reason']}")


if __name__ == "__main__":
    asyncio.run(main())
