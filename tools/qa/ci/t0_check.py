#!/usr/bin/env python3
"""T0 checks that do not need Godot: required files, JSON, proposed budget."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

REQUIRED = [
    "docs/qa/qa-strategy.md",
    "docs/qa/performance-budget.md",
    "docs/qa/ci-tiers.md",
    "docs/qa/s0-spike-plan.md",
    "docs/qa/s0-mac-run-steps.md",
    "docs/qa/test-layout.md",
    "docs/qa/windows-testers.md",
    "config/perf/budgets.json",
    "tools/qa/perf_run/schema/perf_result.schema.json",
    "tools/qa/perf_run/perf_run.py",
    "tests/qa/test_perf_run.py",
    "tests/spikes/s0/project.godot",
    ".github/workflows/qa-t0.yml",
    ".github/workflows/qa-t1.yml",
    ".github/workflows/qa-t2.yml",
    ".github/workflows/qa-t5.yml",
    ".github/ISSUE_TEMPLATE/windows-tester-report.yml",
]


def main() -> int:
    missing = [path for path in REQUIRED if not (ROOT / path).is_file()]
    if missing:
        print("T0 missing files:")
        for path in missing:
            print(f"  {path}")
        return 1
    budget = json.loads((ROOT / "config" / "perf" / "budgets.json").read_text(encoding="utf-8"))
    schema = json.loads(
        (ROOT / "tools" / "qa" / "perf_run" / "schema" / "perf_result.schema.json").read_text(encoding="utf-8")
    )
    if budget.get("status") != "proposed" or budget.get("ratified") is not False:
        print("T0: budgets.json must stay proposed until S-0 ratifies it")
        return 1
    frame = budget["frame"]
    if frame["target_fps"] != 30 or frame["internal_width"] != 1280 or frame["internal_height"] != 720:
        print("T0: proposed frame target is 30 fps at 1280x720")
        return 1
    if frame["heat_soak_minutes_min"] != 15:
        print("T0: proposed heat-soak is 15 minutes")
        return 1
    if budget["memory"]["game_process_bytes_max"] != 3221225472:
        print("T0: proposed game process cap is 3 GiB")
        return 1
    if budget["ci"]["windows_runner_spec"] != "unverified until first T5 run":
        print("T0: Windows runner spec must stay unverified until a real T5 artifact is read")
        return 1
    if schema.get("title") != "perf_run result":
        print("T0: perf schema title changed")
        return 1
    if (ROOT / "game" / "project.godot").is_file():
        print("T0: game/project.godot is present. T2/T5 will run it instead of skipping.")
    else:
        print("SKIP note: game/project.godot is absent. T2 and T5 skip that project. Not a T0 failure.")
    print("T0 file and budget checks passed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
