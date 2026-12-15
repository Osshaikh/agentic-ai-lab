"""Module 4, Step 4: Tool approval gating, auto-approval rules, and harness skills.

Run:
    python labs/04_agent_harness/04_approvals_and_skills.py
"""

import asyncio
import json
import shutil
import subprocess
import sys
import warnings

warnings.filterwarnings("ignore")

from agent_framework import (
    FileSkill,
    FileSkillScript,
    FileSkillsSource,
    FileSystemAgentFileStore,
    SkillsProvider,
    create_harness_agent,
    set_agent_mode,
)
from workshop_utils import get_chat_client, setup_tracing

from _helpers import HARNESS, REPO_ROOT, WORK_ROOT, render


def approve_txt_writes(function_call) -> bool:
    """Auto-approve writes to .txt files; anything else still requires human approval."""
    raw = function_call.arguments or "{}"
    args = json.loads(raw) if isinstance(raw, str) else raw
    return str(args.get("file_name", "")).endswith(".txt")


def run_skill_script(skill: FileSkill, script: FileSkillScript, args: list[str] | None = None) -> str:
    done = subprocess.run(
        [sys.executable, str(script.full_path), *(args or [])],
        capture_output=True,
        text=True,
        timeout=30,
    )
    return (done.stdout + done.stderr).strip() or "(no output)"


async def main() -> None:
    setup_tracing()
    client = get_chat_client()

    gated_dir = WORK_ROOT / "gated"
    shutil.rmtree(gated_dir, ignore_errors=True)
    gated_dir.mkdir(parents=True, exist_ok=True)

    # --- Part A: Default approval gating (blocks all writes) ------------------
    print("=== Part A: Gated write (paused for human approval) ===")
    gated_agent = create_harness_agent(
        client=client,
        name="GatedAgent",
        file_access_store=FileSystemAgentFileStore(gated_dir),
        disable_web_search=True,
        disable_file_memory=True,
        **HARNESS,
    )
    gated_session = gated_agent.create_session()
    set_agent_mode(gated_session, "execute")

    result = await gated_agent.run(
        "Write a file called report.txt containing the text 'quarterly numbers'.",
        session=gated_session,
    )
    pending = [
        c.function_call.name
        for m in result.messages
        for c in m.contents
        if getattr(c, "type", "") == "function_approval_request"
    ]
    print("  pending approvals:", pending)
    print("  files written    :", [p.name for p in gated_dir.iterdir()] or "none (gated!)")

    # --- Part B: Auto-approval rule (.txt allowed, .md still gated) -----------
    print("\n=== Part B: Auto-approve .txt writes, keep .md gated ===")
    auto_agent = create_harness_agent(
        client=client,
        name="AutoApproveAgent",
        file_access_store=FileSystemAgentFileStore(gated_dir),
        file_access_disable_readonly_tool_approval=True,
        auto_approval_rules=[approve_txt_writes],
        disable_web_search=True,
        disable_file_memory=True,
        **HARNESS,
    )
    auto_session = auto_agent.create_session()
    set_agent_mode(auto_session, "execute")

    await render(
        auto_agent,
        "Write a file called report.txt containing the text 'quarterly numbers'.",
        auto_session,
    )
    print("  files written after .txt:", sorted(p.name for p in gated_dir.iterdir()))

    blocked_session = auto_agent.create_session()
    set_agent_mode(blocked_session, "execute")
    blocked = await auto_agent.run(
        "Write a file called report.md containing the text 'markdown version'.",
        session=blocked_session,
    )
    still_pending = [
        c.function_call.name
        for m in blocked.messages
        for c in m.contents
        if getattr(c, "type", "") == "function_approval_request"
    ]
    print("  still pending for .md   :", still_pending)
    print("  files on disk           :", sorted(p.name for p in gated_dir.iterdir()))

    # --- Part C: Skills inside the harness ------------------------------------
    print("\n=== Part C: SkillsProvider inside create_harness_agent ===")
    skilled = create_harness_agent(
        client=client,
        name="SkilledAgent",
        skills_provider=SkillsProvider(
            FileSkillsSource(str(REPO_ROOT / "skills"), script_runner=run_skill_script)
        ),
        auto_approval_rules=[SkillsProvider.all_tools_auto_approval_rule],
        disable_web_search=True,
        disable_file_memory=True,
        disable_todo=True,
        **HARNESS,
    )
    skilled_session = skilled.create_session()
    set_agent_mode(skilled_session, "execute")
    await render(
        skilled,
        "What skills do you have available? Then use one to convert 26.2 miles to kilometres.",
        skilled_session,
    )


if __name__ == "__main__":
    asyncio.run(main())
