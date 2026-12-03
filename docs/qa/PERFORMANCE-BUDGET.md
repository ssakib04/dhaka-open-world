# Performance Budget — Dhaka Open World

| Field | Value |
| --- | --- |
| Owner | QA & Performance Engineer |
| Reports to | GTA-1 |
| Status | **Template. Every numeric target in this file is a proposed assumption.** On `feature/optimization` for review. Not a merge gate, and not a project decision until a figure is accepted and merged (`ADR-0001`). |
| Grounding | Remote `813d15250997c8f55db18d0b7511e7185335bb8c` on 2026-12-04, Asia/Dhaka (UTC+6). The reference machine below is a later owner constraint, not a figure from that commit. |

## Status of the numbers

**All FPS, frame-time, memory, hitch, draw-call, soak, and density figures below are proposed assumptions.** They are not sourced from accepted project numbers. The bootstrap repository contains no measured or accepted performance budgets. `ARCHITECTURE.md` at `813d152` is explicit: “Define performance budgets only after a playable prototype can be measured.”

**No measurement has been taken** on the owner’s machine or on any other machine. There is no engine and no playable prototype yet (`ADR-0002`). These figures are not merge gates, and they are not statements about how a MacBook Air M2 performs.

A number may be promoted from **proposed** to **accepted** only when:

1. A playable prototype can actually be measured on the owner’s MacBook Air M2 (configuration recorded as in section 8), and
2. The figure is written into an agreed project document or derived from a recorded run (commit SHA, hardware, scene, preset, method, raw output), including the sustained window in section 3, and
3. GTA-1 or the relevant design / architecture owner accepts it (an ADR or an update to this file after merge).

Until then, treat every figure as a starting template for discussion. Do not report “we are hitting 60 FPS”, “within budget”, or any MacBook Air M2 performance result unless a real run exists and this file’s accepted section has been updated.

Companion process: `QA-STRATEGY.md` (when perf tests enter CI), `HONESTY-RULES.md` (what “tested” means).

Grand Theft Auto VI is a quality and gameplay reference only (`ADR-0003`). It is **not** a source of the numbers in this file, and nothing should be copied from it to justify a budget.

## 1. Reference machine (proposed conditions)

The proposed tiers in this file are written for the owner’s development and target machine: a **MacBook Air with an M2** (Apple silicon). That is a QA constraint for this template. It is not an accepted ADR. `PROJECT_ROADMAP.md` Milestone 6 still has an open TODO to define the release platform, so this section does not choose the ship platform for the project.

What is known about that class of machine, without any performance claim:

- Apple silicon with an integrated GPU. There is no discrete GPU and no separate VRAM pool. CPU and GPU share one unified memory.
- The chassis is passively cooled. A long load can reduce clocks. **How far clocks or frame rate move has not been measured.** This template therefore requires a sustained-load soak (section 3), not a short burst.
- On this machine the frame is presented through **Metal**. That is the graphics API of the measurement context. It is not an engine selection. `ADR-0002` still stands: no game engine is selected.

What has **not** been read from the owner’s machine, and must not be guessed:

- 13-inch or 15-inch model
- Unified memory size (the M2 Air was sold with 8 GB, 16 GB, or 24 GB)
- GPU core count (8-core or 10-core)
- macOS version, power state, and the resolution the panel is actually using

| Item | Proposed assumption |
| --- | --- |
| Machine | The owner’s MacBook Air M2. The run records the model, chip, GPU core count, unified memory bytes, and macOS version from the machine. |
| Power | Plugged in, default energy mode, for the sustained gate. Say so in the log. A battery run is a different condition and is not substituted for the plugged-in window. |
| Display | Built-in panel. Proposed framebuffer is a scaled or windowed mode at or below **1920×1200**, not an unverified native-pixel count. Record both the framebuffer and the panel mode the machine reports. |
| Quality preset | A medium preset, once the engine defines presets. A “High” preset at a native retina framebuffer is not this template’s proposed target. |
| Storage | Internal SSD |
| Graphics API | Metal, via the engine’s macOS backend once an engine exists |

Free GitHub-hosted runners are not this Mac, even when the runner is macOS. A CI number may be used as a regression canary only after it is calibrated against a recorded run on this machine, or it must be labelled “CI runner only.” It is not an M2 result. CI stays within free GitHub Actions limits.

## 2. FPS tiers (proposed)

Intended scenes, once they exist, are traverses of the opening district: Mirpur 10, Mirpur 11, Pallabi, and Agargaon (`ADR-0004`). Measured as completed frames per second over the **sustained window** in section 3, at the proposed framebuffer and medium preset. Prefer both average FPS and frame-time percentiles. Average FPS alone can hide hitching. A one-minute burst is not the tier.

| Tier | Proposed assumption | Role |
| --- | --- | --- |
| Floor (minimum playable) | **30 FPS** average over the sustained window (33.3 ms) | Below this on the owner’s MacBook Air M2, in the agreed scenes, is a fail once budgets are accepted. This is not a claim that the machine holds 30 FPS. |
| Target | **60 FPS** average over the sustained window (16.7 ms) at the proposed framebuffer and medium preset | Proposed ship-intent for this template. This is not a claim that the M2 Air reaches 60 FPS. |
| Stretch | **60 FPS** over the sustained window at a higher preset, or at a larger framebuffer on the same machine | Aspirational; not a gate in this template |

No tier above has been measured.

## 3. Frame time, hitching, and sustained load (proposed)

Pass/fail uses the sustained window. The burst interval is recorded so it is not mistaken for the result.

| Interval | Proposed assumption |
| --- | --- |
| Warmup | **3 minutes** of the same traverse, discarded |
| Burst (informational only) | The next **60 seconds**. Label it burst. It does not pass or fail a tier. |
| Sustained window / soak | The next **15 minutes** of the looped traverse. Averages, percentiles, hitches, memory, and streaming for the tiers come from this window. |

If CPU or GPU frequency, or package power, is still falling at the end of the 15 minutes, the window was too short for this passively cooled machine. Extend the capture, say so, and do not report the short window as sustained. **No throttle delta is proposed**, because none has been measured. The soak exists so a real drop is visible later. It is not a measurement of one.

| Metric | Proposed assumption |
| --- | --- |
| Target average frame time | ≤ 16.7 ms over the sustained window (60 FPS target) |
| Floor average frame time | ≤ 33.3 ms over the sustained window (30 FPS floor) |
| 99th percentile frame time | ≤ 33.3 ms over the sustained window at the 60 FPS target |
| Hitch definition | Any frame whose time is **> 50 ms** |
| Hitch rate | ≤ **2** hitches per 10 seconds inside the sustained window |
| Streaming hitch (p95 duration of frames that meet the hitch definition, during chunk load/unload in the sustained window) | **< 100 ms** |
| Burst versus sustained | Report both averages. A burst-only capture is not a result against this budget. |

Camera cuts, first-load, and shader or pipeline compilation (including Metal shader compile) are measured **separately** from the sustained traverse and are not mixed into that average. A later recovery of average FPS does not erase a first-load hitch.

## 4. Memory (proposed)

There is **one shared budget**. Unified memory serves the CPU and the GPU. Do not add a VRAM ceiling on top of a RAM ceiling. A tool that reports “GPU memory” on this machine is reporting part of the same pool, not a second 8 GB device.

The installed size has not been read. Use only the row that matches a reading from the machine. If the size is unknown, do not pick a row and do not claim the process fits.

| Installed unified memory (read from the machine) | Proposed shared ceiling after warmup, held through the sustained window |
| --- | --- |
| 8 GB | **≤ 4 GB** for the process, including Metal allocations in that footprint |
| 16 GB | **≤ 8 GB** on the same basis |
| 24 GB | **≤ 12 GB** on the same basis |

The ceiling is half the installed pool so macOS and the GPU have room in the same memory. That half is a proposed assumption, not a measurement of pressure on an M2.

| Metric | Proposed assumption | Notes |
| --- | --- | --- |
| Shared footprint | The matching row above | One number. Engine-reported allocations, the process footprint, and a “GPU memory” counter are not three budgets. |
| Soak / leak | Across the sustained window, growth **< 50 MB / 10 minutes** once warmup and caches have finished | Same proposed rate as a leak watch, now taken on the soak, not on a one-minute sample |
| Memory pressure | A jetsam kill, or a sustained window that only completes by compressing the machine into swap thrash, is a fail once this row is accepted | No pressure figure has been measured |

Record which source produced the footprint. Sources are not interchangeable, and none of them is a separate VRAM pool.

## 5. Streaming and chunk-load (proposed)

Open-world streaming is expected to be a primary risk on this machine because disk reads, CPU instance work, and GPU resources share one memory pool, and a long drive is the sustained window rather than a cold first minute. `ARCHITECTURE.md` still has an open TODO to define the unit of streaming or loading for the four-area opening district. These numbers are placeholders until that scheme exists.

| Metric | Proposed assumption |
| --- | --- |
| Prefetch | A chunk should finish loading before it is required for collision or a fully presented view, given the project’s (still undefined) prefetch radius and typical travel speed |
| Time from “needed” to “ready” | **≤ 2 s** for a single chunk during the sustained traverse, not only on a cold start |
| Stall caused by stream I/O, instantiate, or memory pressure | Counted under the hitch budget in section 3 |
| Pop-in | Geometry or collision must not appear inside a to-be-defined near radius; exact radius is TBD with the streaming design |

If no streaming system exists yet, these rows stay proposed and unmeasured.

## 6. Draw calls (proposed)

Draw-call ceilings depend on the engine and on the API. On this machine the API is Metal, and submissions share memory bandwidth with the CPU. This figure is a coarse conversation starter for that constraint, not a measured limit of the M2.

| Metric | Proposed assumption |
| --- | --- |
| Metal draws / GPU submissions visible in a dense street view at the proposed framebuffer and medium preset | **≤ 1,500** as a soft ceiling |
| Action if exceeded | Profile before raising the ceiling; do not silently raise the budget to match a bad scene |

Replace this with engine-native Metal stats (encoders, passes, instanced draws) once the renderer is known. Until then the 1,500 figure is only a proposed assumption.

## 7. Traffic and NPC density (proposed)

Gameplay density is a design choice and, in the current roadmap, a **Milestone 3** concern. The Milestone 2 outcome does not include traffic AI. `PROJECT_ROADMAP.md` still has an open TODO to record that exclusion. `DEVELOPMENT_BACKLOG.md` still has “Define a minimum density for the prototype streets” as a TODO. These caps are a **named load** for a future soak on the MacBook Air M2, not a lock on design, and not a count the machine has been shown to render.

| Metric | Proposed assumption (dense urban intersection in the opening district, camera at street level, sustained window) |
| --- | --- |
| Visible vehicles | **≤ 25** |
| Visible pedestrians / NPCs | **≤ 50** |
| Simulated-but-not-visible radius | TBD with the simulation design; tests must name the radius they used |

A perf run must record the actual counts and the scene, not only “default map.” Replace these figures when Milestone 3 density targets are written in the roadmap or backlog.

## 8. How to measure (once a build exists)

Do not claim a measurement until all of the following are recorded. **None of this has been run.**

1. **Commit SHA** of the build
2. **Hardware**, read from the machine: MacBook Air M2, 13-inch or 15-inch, GPU core count, unified memory bytes, macOS version, and whether the power adapter is connected. Do not record a separate VRAM capacity.
3. **Scene**, path or camera script, quality preset, framebuffer, and panel mode (name which of Mirpur 10, Mirpur 11, Pallabi, Agargaon were traversed)
4. **Method**, free tools only: Xcode Instruments (Time Profiler, Game Memory, Metal System Trace, Allocations), the engine’s built-in profiler, Metal HUD, Activity Monitor, or `powermetrics` for clocks and package power. No paid profiler, overlay, or cloud service.
5. **Duration**: warmup, the informational burst, and the full sustained window. Shader and pipeline compile called out separately.
6. **Raw output** or a stored trace, not only a paraphrased “about 60”

A trace that stops at the burst interval does not satisfy this section. Until a build and one of the free tools above exist, there is nothing to run. This file is not a substitute for a run, and it is not an M2 benchmark.

## 9. Promotion and revision

- Proposed rows stay labelled **proposed** in this file.
- When a figure is accepted, move or relabel it in an “Accepted budgets” section and cite the source (doc path, ADR, or run evidence from the owner’s MacBook Air M2, including the sustained window).
- Revise when the machine’s exact configuration is read, after engine selection, after the first captured soak on the playable prototype, or when design writes density or streaming rules.
