"""Module 6, Step 1: Evaluate the Contoso support bot against a 6-case golden dataset.

Run:
    python labs/06_evaluation/01_golden_set.py
"""

import asyncio
import re
import warnings

warnings.filterwarnings("ignore", message=".*is experimental.*")

from agent_framework import LocalEvaluator, evaluate_agent, evaluator
from workshop_utils import get_chat_client, setup_tracing

from _contoso import (
    CASES,
    LOCAL_EVALUATOR,
    ORDERS,
    POLICY,
    build_support_agent,
    expected_tool_calls_for,
)


@evaluator(name="naive_overlap")
def naive_overlap(response: str, expected_output: str) -> dict:
    """Deliberately flawed word-recall metric shown so you see why we reject it."""
    want = set(re.findall(r"\w+", expected_output.lower()))
    got = set(re.findall(r"\w+", response.lower()))
    score = len(want & got) / len(want) if want else 0.0
    return {
        "score": score,
        "threshold": 0.7,
        "reason": f"word recall {score:.2f} (stopwords included)",
    }


async def main() -> None:
    setup_tracing()
    print(f"[fixtures] {len(ORDERS)} orders, {len(CASES)} golden cases, policy {POLICY['policy_id']}")

    support_agent = build_support_agent(get_chat_client())
    queries = [c["query"] for c in CASES]
    expected = [c["expected_output"] for c in CASES]
    exp_tools = expected_tool_calls_for(CASES)

    print("\nRunning golden dataset (5 fact/tool checks + naive overlap side-by-side)...")
    gold, naive = await evaluate_agent(
        agent=support_agent,
        queries=queries,
        expected_output=expected,
        expected_tool_calls=exp_tools,
        evaluators=[LOCAL_EVALUATOR, LocalEvaluator(naive_overlap)],
    )

    print(f"\nGOLDEN SET (5 checks): {gold.passed}/{gold.total} items passed")
    for item in gold.items:
        marks = " ".join(f"{s.name}={'PASS' if s.passed else 'FAIL'}" for s in item.scores)
        print(f"  [{item.status}] {(item.input_text or '')[:44]!r}")
        print(f"        {marks}")

    refusal = next(i for i in gold.items if "CR-9999" in (i.input_text or ""))
    detail = " ".join(f"{s.name}={'PASS' if s.passed else 'FAIL'}" for s in refusal.scores)
    print(f"\nREFUSAL CASE (CR-9999): {refusal.status} | {detail}")
    print(f"  Bot said: {refusal.output_text}")

    print("\nPer-check breakdown:")
    for name, counts in gold.per_evaluator.items():
        print(f"  {name:22} {counts['passed']} passed / {counts['failed']} failed")

    print(f"\nComparison — Naive word overlap: {naive.passed}/{naive.total} items passed")
    for item in naive.items:
        print(f"  [{item.status}] {(item.input_text or '')[:40]!r} — {item.scores[0].sample['reason']}")


if __name__ == "__main__":
    asyncio.run(main())
