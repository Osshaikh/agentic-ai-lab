"""Run all plain-Python workshop labs (M1–M8) and verify every script succeeds.

Usage:
    python run_all.py               # run smoke_test + all M1–M8 scripts
    python run_all.py --only 01 02  # run only selected module prefixes
"""

from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent
LABS_DIR = REPO_ROOT / "labs"


def discover_scripts(prefixes: list[str] | None) -> list[Path]:
    scripts: list[Path] = []
    if not prefixes:
        scripts.append(REPO_ROOT / "smoke_test.py")
    for mod_dir in sorted(LABS_DIR.iterdir()):
        if not mod_dir.is_dir():
            continue
        if prefixes and not any(mod_dir.name.startswith(p) for p in prefixes):
            continue
        for py in sorted(mod_dir.glob("[0-9][0-9]_*.py")):
            scripts.append(py)
    return scripts


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify all plain-Python workshop labs.")
    parser.add_argument("--only", nargs="+", metavar="PREFIX", help="Module prefixes, e.g. 01 04 08")
    parser.add_argument("--timeout", type=int, default=240, help="Per-script timeout in seconds")
    args = parser.parse_args()

    scripts = discover_scripts(args.only)
    if not scripts:
        print("No scripts matched.", file=sys.stderr)
        return 1

    print(f"Running {len(scripts)} script(s) with {sys.executable}\n")
    failures: list[tuple[Path, str]] = []

    for script in scripts:
        rel = script.relative_to(REPO_ROOT)
        print(f"  {str(rel):<55}", end="", flush=True)
        t0 = time.time()
        try:
            proc = subprocess.run(
                [sys.executable, str(script)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                timeout=args.timeout,
            )
            dt = time.time() - t0
            if proc.returncode == 0:
                print(f"PASS ({dt:.1f}s)")
            else:
                print(f"FAIL ({dt:.1f}s)")
                tail = (proc.stderr or proc.stdout).strip().splitlines()[-10:]
                failures.append((rel, "\n      ".join(tail)))
                print("      " + "\n      ".join(tail))
        except subprocess.TimeoutExpired:
            print(f"TIMEOUT ({args.timeout}s)")
            failures.append((rel, f"Timed out after {args.timeout}s"))

    print()
    if failures:
        print(f"FAILED: {len(failures)}/{len(scripts)} script(s) failed.")
        return 1
    print(f"ALL {len(scripts)} SCRIPT(S) PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
