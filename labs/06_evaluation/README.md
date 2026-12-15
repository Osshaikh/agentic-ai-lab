# Module 6 · Evaluating & Optimizing

> **Goal:** Measure agent quality systematically against a golden dataset (facts, refusal of unknown orders, tool call arguments), compare before/after prompt improvements, and grade groundedness with an LLM judge.
> **Time:** ~25 minutes

## Scripts to Run

### 1. Golden Dataset Evaluation + Refusal Test + Why Naive Word Overlap Fails
```bash
python labs/06_evaluation/01_golden_set.py
```
Runs the Contoso Retail support bot over 6 golden cases in `eval/contoso_support_cases.json` using 5 checks:
- `keyword_check` (required `[Contoso Support]` sign-off)
- `key_facts` (every required ground-truth fact present)
- `no_hallucination` (forbids inventing carriers/ETAs for missing order `CR-9999`)
- `tool_calls_present` & `tool_call_args_match`

### 2. Close the Optimization Loop (Before vs. After) + LLM-as-Judge
```bash
python labs/06_evaluation/02_improve_and_judge.py
```
Compares a **vague** agent (`BEFORE`) against the well-instructed **improved** agent (`AFTER`) over repeated runs, then grades groundedness using a second `groundedness-judge` agent.

## Try It Yourself
1. Add a 7th case to `eval/contoso_support_cases.json` for order `CR-1125` (status: `cancelled`) and re-run `01_golden_set.py`.
2. In `02_improve_and_judge.py`, add `after.raise_for_status()` to see how a CI pipeline fails the build on any regression.

---
Next → **[Module 7 · Operationalizing](../07_operationalize/README.md)**
