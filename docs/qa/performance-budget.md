# Performance Budget — Dhaka Open World

| Field | Value |
| --- | --- |
| Owner | QA & Performance Engineer |
| Reports to | GTA-1 |
| Status | **Proposed.** Not measured. Not ratified. Not a merge gate. |
| Machine | Owner's MacBook Air M2, 8 GB unified RAM (owner-stated). Fanless. Integrated GPU. One memory pool. |
| Engine | Godot 4.7.x, pending spike S-0. CI pin 4.7.2-stable. Not fully accepted. |

## Status of the numbers

**No measurement has been taken** on the MacBook Air, on a Windows PC, or on a GitHub runner. Nothing in this file is an M2 performance result, a Windows result, or a statement that the game holds 30 fps.

The figures are the proposed section 7 budget from `INTEGRATION_GUIDELINES.md` as read on `feature/architecture` at `57b2845` (PR #2, open, not merged). They are encoded in `config/perf/budgets.json` with `"status": "proposed"` and `"ratified": false`. S-0 has to ratify or replace them. `ARCHITECTURE.md` on `develop` still says to define budgets only after a playable prototype can be measured. That sentence still holds: these rows are a template, not the measurement.

A number becomes accepted only when a playable run on the owner's Mac records it (commit, machine, scene, renderer, driver, soak, raw JSON) and GTA-1 or the architect accepts it. Until then, do not report "30 fps" or "within budget" as a fact.

`config/perf/budgets.json` is the machine-readable copy. If this page and that file disagree, the file is what `perf_run` embeds, and both must be updated together.

## 1. Reference machine

| Item | What is known | What is not |
| --- | --- | --- |
| Computer | MacBook Air M2, the only dev machine | macOS version, free disk, GPU core count, 13-inch or 15-inch panel |
| Memory | 8 GB unified, owner-stated. CPU and GPU share it. No separate VRAM budget | A measured process footprint |
| Cooling | Passive. The proposed gate is a 15 minute heat-soak, not a one minute burst | How far clocks move. That has not been measured |
| Graphics | On this Mac the frame is Metal. The spike sets Godot Forward+. Mobile is still allowed by ADR-001 | Which driver a real run actually started |
| Windows | The demo is supposed to ship on Mac and Windows | Any Windows frame time. There is no second PC. See `windows-testers.md` |

Free GitHub-hosted runners are not this laptop. There is no GPU CI. A runner log is not an M2 result.

Windows `windows-latest` CPU, RAM, and image are **unverified until first T5 run**. The T5 job uploads `runner-info.txt` from the machine it got. Do not fill those blanks from a docs page.

## 2. Proposed frame, memory, and soak

| Proposed item | Value |
| --- | --- |
| Internal resolution | 1280×720, upscale proposed, not chosen |
| Floor | 30 fps average over the heat-soaked window (33.3 ms) |
| 99th percentile frame time | ≤ 40 ms |
| Heat-soak | ≥ 15 minutes continuous. Warmup and short bursts are not the gate |
| Game-thread logic | ≤ 8 ms on that same run |
| GPU | ≤ 20 ms (proposed; not a captured GPU pass) |
| Unallocated margin | ≥ 5 ms |
| Game process | ≤ 3 GiB (3221225472 bytes), the proposed reading of "≤ 3 GB" |
| Editor process | ≤ 3 GiB for the M2-scale scene |
| Tile load | no frame > 50 ms |
| Tile streaming | ≤ 3 ms/frame amortised |
| Draw calls | ≤ 1,500 in a dense view |
| Triangles | ≤ 2 million with LOD |

Density in the JSON follows section 7: **460 simulated pedestrians, at most 60 animated** (at most 400 statistical/lite, at most 60 animated, at most 8 full), and 60 simulated vehicles (at most 12 full mesh, at most 4 full physics). That is a named load, not a count the Mac has rendered. There is no separate cap of 50 visible pedestrians.

## 3. How a run is recorded

`tools/qa/perf_run` writes JSON with CPU model, GPU model, OS, RAM, average frame time, p99 frame time, peak memory, git SHA, and this budget. The stub scene `res://scenes/stub_perf.tscn` is always `synthetic: true`. Headless runs are synthetic. `heat_soaked: true` requires a windowed run of at least 15 minutes.

Tools for the Mac stay free: Godot's monitors, Xcode Instruments, Metal HUD, Activity Monitor, `powermetrics`. No paid profiler.

The owner's command is `tools/qa/perf_run/run_s0_macos.sh`. It has not been run on the M2 Air.

## 4. What would revise this page

- S-0 ratifies or rejects these numbers.
- The first heat-soaked JSON from the owner's Mac is read.
- macOS version or GPU core count is read off the machine.
- A T5 artifact is read, and only then may a Windows runner spec be copied from that artifact.
