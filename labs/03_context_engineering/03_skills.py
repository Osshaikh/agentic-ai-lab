"""Module 3, Step 3: Progressive disclosure with file-based and code-defined skills.

Run:
    python labs/03_context_engineering/03_skills.py
"""

import asyncio
import json
import subprocess
import sys
from pathlib import Path
from textwrap import dedent

from agent_framework import (
    Agent,
    AggregatingSkillsSource,
    FileSkill,
    FileSkillScript,
    FileSkillsSource,
    InMemorySkillsSource,
    InlineSkill,
    SkillFrontmatter,
    SkillsProvider,
    SkillsSourceContext,
    ToolApprovalMiddleware,
)
from workshop_utils import get_chat_client, setup_tracing

REPO_ROOT = Path(__file__).resolve().parents[2]


def run_skill_script(skill: FileSkill, script: FileSkillScript, args: list[str] | None = None) -> str:
    """Execute a file skill's Python script in a subprocess."""
    done = subprocess.run(
        [sys.executable, str(script.full_path), *(args or [])],
        capture_output=True,
        text=True,
        timeout=30,
    )
    return (done.stdout + done.stderr).strip() or "(no output)"


# Code-defined (in-process) skill for volume conversions
volume_skill = InlineSkill(
    frontmatter=SkillFrontmatter(
        name="volume-converter",
        description="Convert between gallons and liters using a conversion factor.",
    ),
    instructions=dedent("""\
        Use this skill to convert between gallons and liters.
        1. Read the conversion-table resource to find the factor.
        2. Call the convert script with exactly two arguments: value and factor.
    """),
)


@volume_skill.resource(name="conversion-table", description="Volume conversion factors")
def volume_table() -> str:
    return dedent("""\
        Formula: result = value x factor
        | From    | To      | Factor   |
        |---------|---------|----------|
        | gallons | liters  | 3.78541  |
        | liters  | gallons | 0.264172 |
    """)


@volume_skill.script(
    name="convert",
    description="Convert a value. Takes exactly two arguments: value and factor.",
)
def convert_volume(value: float, factor: float) -> str:
    return json.dumps({"value": value, "factor": factor, "result": round(value * factor, 4)})


async def main() -> None:
    setup_tracing()

    skills_source = AggregatingSkillsSource(
        [
            FileSkillsSource(str(REPO_ROOT / "skills"), script_runner=run_skill_script),
            InMemorySkillsSource([volume_skill]),
        ]
    )

    converter = Agent(
        client=get_chat_client(),
        name="ConverterAgent",
        instructions="You convert units. Always use a skill rather than doing the arithmetic yourself.",
        context_providers=[SkillsProvider(skills_source)],
        middleware=[
            ToolApprovalMiddleware(
                auto_approval_rules=[SkillsProvider.all_tools_auto_approval_rule]
            )
        ],
    )

    print("Discovered skill catalog (sent up front — just 1 line each):")
    for skill in await skills_source.get_skills(SkillsSourceContext(agent=converter)):
        print(f"  [skill] {skill.frontmatter.name}: {skill.frontmatter.description}")

    print("\nRunning two conversions in one turn (1 disk skill + 1 inline skill)...")
    answer = await converter.run(
        "Two conversions please: how many km is 26.2 miles, "
        "and how many liters is a 5-gallon bucket?",
        session=converter.create_session(),
    )
    print("\nAgent:\n", answer)


if __name__ == "__main__":
    asyncio.run(main())
