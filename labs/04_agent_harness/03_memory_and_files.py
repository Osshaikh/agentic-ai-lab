"""Module 4, Step 3: Durable FileMemoryProvider + scoped FileAccessProvider.

Run:
    python labs/04_agent_harness/03_memory_and_files.py
"""

import asyncio
import shutil
import warnings

warnings.filterwarnings("ignore")

from agent_framework import (
    FileSystemAgentFileStore,
    create_harness_agent,
    set_agent_mode,
)
from workshop_utils import get_chat_client, setup_tracing

from _helpers import HARNESS, WORK_ROOT, render


async def main() -> None:
    setup_tracing()
    client = get_chat_client()

    # Clean scratch directory so every run starts fresh
    memory_dir = WORK_ROOT / "memory"
    data_dir = WORK_ROOT / "data"
    shutil.rmtree(memory_dir, ignore_errors=True)
    shutil.rmtree(data_dir, ignore_errors=True)
    memory_dir.mkdir(parents=True, exist_ok=True)
    data_dir.mkdir(parents=True, exist_ok=True)

    # --- Part A: Durable file memory ------------------------------------------
    print("=== Part A: FileMemoryProvider (survives compaction) ===")
    memo_agent = create_harness_agent(
        client=client,
        name="MemoAgent",
        file_memory_store=FileSystemAgentFileStore(memory_dir),
        disable_web_search=True,
        **HARNESS,
    )
    memo_session = memo_agent.create_session()
    # Switch to execute mode so strict reasoning models (like GPT-6) write directly.
    set_agent_mode(memo_session, "execute")

    await render(
        memo_agent,
        "Remember this for later: our production database is PostgreSQL 16 and it is "
        "deployed in eastus2. Save it to a memory file called infra.md.",
        memo_session,
    )
    print("\n--- memory files on disk ---")
    for path in sorted(memory_dir.rglob("*")):
        if path.is_file():
            print(f"  {path.relative_to(memory_dir)} ({path.stat().st_size} bytes)")

    print("\n--- recalling from memory on a later turn ---")
    await render(memo_agent, "Which region is our production database in?", memo_session)

    # --- Part B: Scoped folder access (read CSV, write summary.md) ------------
    print("\n=== Part B: FileAccessProvider (analyse sales.csv -> summary.md) ===")
    (data_dir / "sales.csv").write_text(
        "region,quarter,revenue\n"
        "emea,Q1,120000\n"
        "emea,Q2,138000\n"
        "amer,Q1,210000\n"
        "amer,Q2,199000\n",
        encoding="utf-8",
    )

    data_agent = create_harness_agent(
        client=client,
        name="DataAgent",
        agent_instructions="You analyse CSV files and write concise markdown summaries.",
        file_access_store=FileSystemAgentFileStore(data_dir),
        file_access_disable_readonly_tool_approval=True,
        file_access_disable_write_tool_approval=True,
        disable_web_search=True,
        disable_file_memory=True,
        **HARNESS,
    )
    data_session = data_agent.create_session()
    # CRITICAL for GPT-6 / reasoning models: enter execute mode before asking to write files!
    set_agent_mode(data_session, "execute")

    await render(
        data_agent,
        "Read sales.csv, calculate total revenue per region, and write the result to summary.md.",
        data_session,
    )

    print("\n--- files in data folder ---")
    for path in sorted(data_dir.iterdir()):
        print(f"  {path.name}")
    print("\n--- summary.md ---")
    print((data_dir / "summary.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    asyncio.run(main())
