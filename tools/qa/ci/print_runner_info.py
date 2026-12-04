#!/usr/bin/env python3
"""Print the current machine's OS, CPU, and RAM. Do not invent runner specs."""

from __future__ import annotations

import argparse
import platform
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "perf_run"))

import perf_run  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    host = perf_run.collect_host()
    lines = [
        f"platform={platform.platform()}",
        f"system={platform.system()}",
        f"machine={platform.machine()}",
        f"processor={platform.processor()}",
        f"cpu_model={host['cpu_model']}",
        f"gpu_model={host['gpu_model']}",
        f"ram_bytes={host['ram_bytes']}",
        "note=Values are this process's view of the machine it ran on. Windows GitHub-hosted runner specs stay unverified until this file is read from a real T5 artifact.",
    ]
    text = "\n".join(lines) + "\n"
    args.out.write_text(text, encoding="utf-8")
    sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
