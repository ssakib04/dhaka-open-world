# CI tiers

Free GitHub-hosted runners only. No paid runners, no GPU runners, no paid Godot build. Godot **4.7.2-stable** is downloaded from the official GitHub release and checked against the SHA-512 pinned in `tools/qa/ci/fetch_godot.py`.

These workflows are in the repository. A workflow file is not a green check. A tier has passed only when a GitHub Actions run for that commit finished green and the log was read. This document does not claim that has happened.

`game/project.godot` is the real game and is owned by Gameplay. While that file is absent, T2 and T5 print `SKIP: game/project.godot is absent` and continue. That skip is not a failure. The throwaway spike at `tests/spikes/s0/project.godot` is what those jobs run.

Windows runner CPU, RAM, and OS image are **unverified until first T5 run**. The T5 job writes `runner-info.txt` from the machine it actually landed on and uploads it. Do not copy a guessed spec into this file.

| Tier | Runner | What it runs | When |
| --- | --- | --- | --- |
| T0 | `ubuntu-latest` | Byte-compile the QA Python, check required docs, and check that `config/perf/budgets.json` is still the proposed 30 fps / 1280×720 / 15 minute / 3 GiB budget | pull request |
| T1 | `ubuntu-latest` and `macos-latest` | `pytest tests/qa`: perf_run JSON Schema, parser, proposed budget, spike manifest, WorldTile-shaped fixture, OFL font hash. No Godot, no GPU. This is the engine-free half of C1. | pull request |
| T2 | `ubuntu-latest` and `macos-latest` | Godot `--headless --check-only`, `--import`, smoke, and `--export-pack` on `tests/spikes/s0`. Smoke must print `C7_FONT_OK` (bundled OFL font glyph) and `C3_RATES_OK` (60 Hz physics, max 4 steps, AI 20 Hz). Together with T1 this is C1, and the font line is the automated part of C7. `macos-latest` is the free arm64 label. The job prints the runner's own `uname` and RAM. On 2026-12-04 the macOS jobs were cancelled before any step because GitHub did not assign a hosted runner (`The job was not acquired by Runner of type hosted even after multiple attempts`). That is not a code result. | pull request |
| T3 | none | Heat-soaked capture on the owner's MacBook Air M2. Not a workflow. CI cannot see Metal frame time | local, `tools/qa/perf_run/run_s0_macos.sh` |
| T5 | `windows-latest` | MSVC compile and run of `tests/engine_free/placeholder_test.c` (there is no `libs/` tree and no root CMake; that skip is printed). Then the same pytest suite, then Godot headless smoke (`C7_FONT_OK` included) and `--export-release` of the spike. That is C6 plus the automated part of C7. The exe is uploaded as `s0-windows-export` | pull request, and a Monday 06:17 UTC cron |

The cron is in `.github/workflows/qa-t5.yml`. GitHub schedules workflows from the default branch only. This file is on `feature/optimization`, and the default branch is `main`, so the weekly job does not run until the workflow is on `main`. The pull-request run is the one that can produce a linkable C6 result.

T4 in ADR-008 is a weekly macOS export. The macOS `--export-pack` leg of T2 covers that export on each pull request, so there is no second weekly macOS job.

A hosted runner is not the MacBook Air M2. Its timings are not the performance budget.
