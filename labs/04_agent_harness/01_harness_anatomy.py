"""Module 4, Step 1: Inspect what create_harness_agent wires automatically.

Runs locally with zero LLM calls!

Run:
    python labs/04_agent_harness/01_harness_anatomy.py
"""

import warnings

warnings.filterwarnings("ignore")

from agent_framework import create_harness_agent
from _helpers import HARNESS  # noqa: E402
from workshop_utils import get_chat_client


def main() -> None:
    client = get_chat_client()

    agent = create_harness_agent(
        client=client,
        name="HarnessAgent",
        description="A batteries-included assistant that plans and tracks its work.",
        **HARNESS,
    )

    print("=== 1. Context providers (run in order before every model call) ===")
    for p in agent.context_providers:
        print(f"  - {type(p).__name__:<26} source_id={p.source_id!r}")

    print("\n=== 2. Middleware (outermost first) ===")
    for mw in agent.middleware or []:
        print(f"  - {type(mw).__name__}")

    print("\n=== 3. Auto-attached tools ===")
    for t in agent.default_options.get("tools") or []:
        print(f"  - {t}")

    print("\n=== 4. Compaction budget comparison ===")
    unbudgeted = create_harness_agent(client=client, default_options={"store": False})
    print("  with budgets    :", type(agent.compaction_strategy).__name__)
    print("  without budgets :", unbudgeted.compaction_strategy)
    print("  providers (unbudgeted):", [type(p).__name__ for p in unbudgeted.context_providers])

    print("\n=== 5. Observability source name ===")
    custom = create_harness_agent(client=client, otel_provider_name="cypher.workshop.m4", **HARNESS)
    print("  default otel source :", agent.otel_provider_name)
    print("  custom  otel source :", custom.otel_provider_name)


if __name__ == "__main__":
    main()
