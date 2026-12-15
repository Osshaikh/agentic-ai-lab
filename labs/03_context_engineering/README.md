# Module 3 · Context Engineering

> **Goal:** Control what goes into the model's context window using sessions, custom memory (`ContextProvider`), and on-demand skills (`SkillsProvider`).
> **Time:** ~20 minutes

## Scripts to Run

### 1. Stateless vs. Sessions (Short-Term Memory)
```bash
python labs/03_context_engineering/01_sessions.py
```
**What to notice:** Without a `session`, turn 2 forgets Alice's name. With `session = agent.create_session()`, turn 2 remembers both Alice and hiking.

### 2. Custom Memory (`ContextProvider`)
```bash
python labs/03_context_engineering/02_memory_provider.py
```
**What to notice:** `UserMemoryProvider` runs `before_run` (injects personalized instructions) and `after_run` (extracts and saves `user_name` into `session.state`).

### 3. Skills — On-Demand Expertise (File Skill + Code Skill)
```bash
python labs/03_context_engineering/03_skills.py
```
**What to notice:** Both `unit-converter` (loaded from `skills/unit-converter/SKILL.md` on disk) and `volume-converter` (defined inline in Python) appear in one merged catalog. The agent sees only short one-line descriptions up front, then loads instructions, reference tables, and scripts on demand (`26.2 miles = 42.16 km` and `5 gallons = 18.93 L`).

## Try It Yourself
1. Extend `UserMemoryProvider` in `02_memory_provider.py` to also remember a hobby when the user says `"I love <hobby>"`.
2. Inspect `skills/unit-converter/SKILL.md` and add a new conversion row (e.g. `inches` → `centimeters`, factor `2.54`) to `skills/unit-converter/references/CONVERSION_TABLES.md`, then test it!

---
Next → **[Module 4 · The Agent Harness ★](../04_agent_harness/README.md)**
