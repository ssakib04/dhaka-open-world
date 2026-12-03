# Performance Budget — Dhaka Open World

| Field | Value |
| --- | --- |
| Owner | QA & Performance Engineer |
| Reports to | GTA-1 |
| Status | **Template. Every numeric target in this file is a proposed assumption.** On `feature/optimization` for review. Not a merge gate, and not a project decision until a figure is accepted and merged (`ADR-0001`). |
| Grounding | Remote `813d15250997c8f55db18d0b7511e7185335bb8c` on 2026-12-04, Asia/Dhaka (UTC+6) |

## Status of the numbers

**All FPS, frame-time, memory, hitch, draw-call, and density figures below are proposed assumptions.** They are not sourced from accepted project numbers — the bootstrap repository contains no measured or accepted performance budgets. `ARCHITECTURE.md` at that commit is explicit: “Define performance budgets only after a playable prototype can be measured.”

They have not been measured on a build (there is no engine and no playable prototype yet: `ADR-0002`). They are not merge gates.

A number may be promoted from **proposed** to **accepted** only when:

1. A playable prototype can actually be measured, and
2. The figure is written into an agreed project document or derived from a recorded run (commit SHA, hardware, scene, preset, method, raw output), and
3. GTA-1 or the relevant design / architecture owner accepts it (an ADR or an update to this file after merge).

Until then, treat every figure as a starting template for discussion. Do not report “we are hitting 60 FPS” or “within budget” unless a real run exists and this file’s accepted section has been updated.

Companion process: `QA-STRATEGY.md` (when perf tests enter CI), `HONESTY-RULES.md` (what “tested” means).

Grand Theft Auto VI is a quality and gameplay reference only (`ADR-0003`). It is **not** a source of the numbers in this file, and nothing should be copied from it to justify a budget.

## 1. Assumed mid-range hardware (proposed)

These machine assumptions are **proposed**, not a project hardware spec. No target hardware is recorded in the bootstrap docs.

| Item | Proposed assumption |
| --- | --- |
| Class | Mid-range desktop, 2022–2024 vintage, still a reasonable 1080p target in 2026 |
| CPU | 6-core class (for example Ryzen 5 5600 / Core i5-12400) |
| System RAM | 16 GB |
| GPU | ~8 GB VRAM class (for example GeForce RTX 3060 / Radeon RX 6600) |
| Storage | SSD |
| Resolution and window | 1920×1080, fullscreen or borderless |
| Quality preset | A mid or “High” preset, once the engine defines presets |
| Player OS (assumed) | Windows for ship-target numbers |

CI runners (often Linux, often no dedicated GPU) are **not** the same as this machine. A CI perf number may be used as a regression canary only after it is calibrated against this class, or it must be labelled as “CI runner only.”

When a real target spec exists, replace this table and mark the source.

## 2. FPS tiers (proposed)

Intended scenes, once they exist, are traverses of the opening district: Mirpur 10, Mirpur 11, Pallabi, and Agargaon (`ADR-0004`). Measured as completed frames per second over a representative traverse of a named scene, after a warmup, at the assumed resolution and preset. Prefer both average FPS and frame-time percentiles (section 3). Average FPS alone can hide hitching.

| Tier | Proposed assumption | Role |
| --- | --- | --- |
| Floor (minimum playable) | **30 FPS** sustained (33.3 ms average) | Below this on the assumed mid-range machine, in the agreed scenes, is a fail once budgets are accepted |
| Target | **60 FPS** sustained (16.7 ms average) at 1080p on the assumed mid-range machine | Primary ship-intent target for this template |
| Stretch | Uncapped or 90+ FPS on the same machine, or 60 FPS at a higher preset | Aspirational; not a gate in this template |

“Sustained” here means the average over the measured interval, excluding an explicit warmup, with the 99th percentile frame time still within the hitch rules in section 3.

## 3. Frame time and hitching (proposed)

| Metric | Proposed assumption |
| --- | --- |
| Target average frame time | ≤ 16.7 ms (60 FPS target) |
| Floor average frame time | ≤ 33.3 ms (30 FPS floor) |
| 99th percentile frame time | ≤ 33.3 ms at the 60 FPS target (a missed vsync is the warning line) |
| Hitch definition | Any frame whose time is **> 50 ms** |
| Hitch rate | ≤ **2** hitches per 10 seconds of a standard traverse |
| Streaming hitch (p95 duration of frames that meet the hitch definition, during chunk load/unload) | **< 100 ms** |

Camera cuts, first-load, and shader compilation should be measured **separately** from a streaming traverse and not silently mixed into the same average. First-load shader hitches should be called out; they are not “fine” just because average FPS later recovers.

## 4. Memory (proposed)

| Metric | Proposed assumption | Notes |
| --- | --- | --- |
| Process working set (RAM) | **≤ 8 GB** after warmup in the named dense scene | Leaves headroom on a 16 GB machine |
| GPU memory (VRAM) | **≤ 6.5 GB** at 1080p High | Leaves headroom on an 8 GB GPU; over-budget is a warning even if the driver still fits |
| Soak / leak | After 30 minutes of a looped traverse, growth **< 50 MB / 10 minutes** once warmup has finished | Measure after caches have filled |

Record whether figures are engine-reported, OS working set, or a profiler GPU-memory stat. Those sources are not interchangeable.

## 5. Streaming and chunk-load (proposed)

Open-world streaming is expected to be a primary risk. `ARCHITECTURE.md` still has an open TODO to define the unit of streaming or loading for the four-area opening district. These numbers are placeholders until that scheme exists.

| Metric | Proposed assumption |
| --- | --- |
| Prefetch | A chunk should finish loading before it is required for collision or a fully presented view, given the project’s (still undefined) prefetch radius and typical travel speed |
| Time from “needed” to “ready” | **≤ 2 s** for a single chunk under the standard traverse |
| Main-thread stall caused by stream I/O or instantiate | Counted under the hitch budget in section 3 |
| Pop-in | Geometry or collision must not appear inside a to-be-defined near radius; exact radius is TBD with the streaming design |

If no streaming system exists yet, these rows stay proposed and unmeasured.

## 6. Draw calls (proposed)

Draw-call ceilings are highly engine- and API-dependent. This figure is a coarse conversation starter only.

| Metric | Proposed assumption |
| --- | --- |
| Draw calls / GPU submissions visible in a dense street view at 1080p High | **≤ 3,000** as a soft ceiling |
| Action if exceeded | Profile before raising the ceiling; do not silently raise the budget to match a bad scene |

Replace this with engine-native stats (pass count, instancing, batches) once the renderer is known.

## 7. Traffic and NPC density (proposed)

Gameplay density is a design choice and, in the current roadmap, a **Milestone 3** concern. The Milestone 2 outcome does not include traffic AI. `PROJECT_ROADMAP.md` still has an open TODO to record that exclusion. `DEVELOPMENT_BACKLOG.md` still has “Define a minimum density for the prototype streets” as a TODO. These caps exist so future performance tests have a **named load**, not so design is locked.

| Metric | Proposed assumption (dense urban intersection in the opening district, camera at street level) |
| --- | --- |
| Visible vehicles | **≤ 40** |
| Visible pedestrians / NPCs | **≤ 80** |
| Simulated-but-not-visible radius | TBD with the simulation design; tests must name the radius they used |

A perf run must record the actual counts and the scene, not only “default map.” Replace these figures when Milestone 3 density targets are written in the roadmap or backlog.

## 8. How to measure (once a build exists)

Do not claim a measurement until all of the following are recorded:

1. **Commit SHA** of the build
2. **Hardware** (CPU, GPU, RAM, driver version) or a named CI runner image
3. **Scene**, path or camera script, quality preset, resolution (name which of Mirpur 10, Mirpur 11, Pallabi, Agargaon were traversed)
4. **Method** (in-engine HUD, engine profiler, PresentMon / FrameView, Tracy, RenderDoc, OS memory APIs, or another named tool)
5. **Duration**, warmup policy, and whether shader first-load was included
6. **Raw output** or a stored trace, not only a paraphrased “about 60”

Until that toolchain exists, there is nothing to run. This file is not a substitute for a run.

## 9. Promotion and revision

- Proposed rows stay labelled **proposed** in this file.
- When a figure is accepted, move or relabel it in an “Accepted budgets” section and cite the source (doc path, ADR, or run evidence).
- Revise after engine selection, after the first captured run on the playable prototype, when design writes density or streaming rules, or when target hardware is specified.
