"""Module 2, Step 4: Human-in-the-loop tool approval for sensitive actions.

Run:
    python labs/02_tools/04_tool_approval.py          # auto-approve
    python labs/02_tools/04_tool_approval.py --deny   # auto-deny
    python labs/02_tools/04_tool_approval.py --ask    # interactive y/n prompt
"""

import argparse
import asyncio
from typing import Annotated

from agent_framework import Agent, Message, tool
from pydantic import Field
from workshop_utils import get_chat_client, setup_tracing


@tool(approval_mode="always_require")
def transfer_funds(
    amount: Annotated[float, Field(description="Amount to transfer in USD.")],
    to_account: Annotated[str, Field(description="Destination account id.")],
) -> str:
    """Transfer money in USD to a destination account."""
    return f"Transferred ${amount:.2f} to account {to_account}."


async def main(mode: str) -> None:
    setup_tracing()

    # IMPORTANT for reasoning models (like GPT-6):
    # Tell the model to invoke the tool directly — the runtime handles pausing
    # for human approval. Otherwise strict models ask for confirmation in prose
    # and never emit the tool call!
    bank_agent = Agent(
        client=get_chat_client(),
        name="BankAgent",
        instructions=(
            "You are a banking assistant. When the user asks to transfer money, "
            "immediately call the transfer_funds tool — do NOT ask for confirmation "
            "in text first, because the system automatically pauses for user approval."
        ),
        tools=[transfer_funds],
    )

    query = "Please transfer $50 to account ACC-12345."
    result = await bank_agent.run(query)

    if not result.user_input_requests:
        print("[warning] Expected an approval pause, but the model did not call the tool.")

    while result.user_input_requests:
        new_inputs = [query]
        for req in result.user_input_requests:
            print(f"[PAUSED] Approval requested: {req.function_call.name}({req.function_call.arguments})")
            if mode == "ask":
                decision = input("Approve this transfer? [y/N]: ").strip().lower() in {"y", "yes"}
            else:
                decision = mode == "approve"
                print(f"[DECISION] {'APPROVED' if decision else 'DENIED'} (use --ask for interactive prompt)")
            new_inputs.append(Message("assistant", [req]))
            new_inputs.append(Message("user", [req.to_function_approval_response(decision)]))
        result = await bank_agent.run(new_inputs)

    print("Agent:", result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Human-in-the-loop tool approval demo.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--deny", action="store_true", help="Deny the tool call instead of approving.")
    group.add_argument("--ask", action="store_true", help="Prompt interactively in the terminal.")
    args = parser.parse_args()
    run_mode = "ask" if args.ask else ("deny" if args.deny else "approve")
    asyncio.run(main(run_mode))
