# QA Strategy — Dhaka Open World

| Field | Value |
| --- | --- |
| Owner | QA & Performance Engineer |
| Reports to | GTA-1 |
| Ownership paths (in-repo) | `docs/qa/`, `tests/`, `tools/qa/`, `.github/workflows/`, `config/perf/`. `AGENT_RESPONSIBILITIES.md` on this branch still lists only `docs/qa/` and `tests/`. `docs/architecture/module-boundaries.md` on `feature/architecture` at `57b2845` adds the wider set. That file is not on `develop`. |
| Intended work branch | `feature/optimization` |
| Status | **Draft.** On `feature/optimization` for review. Godot 4.7.x is Accepted-by-Owner pending spike S-0 (ADR-001 on `feature/architecture` at `57b2845`, not merged). Bootstrap ADR-0002 on `develop` still says no engine is selected. This page follows the pending ADR. It is not a project decision until the pull request merges. |
| Grounding | Remote survey on 2026-12-04, Asia/Dhaka (UTC+6), re-checked after the bootstrap commit landed |

## Grounding (what this is based on)

A read-only survey of [github.com/ssakib04/dhaka-open-world](https://github.com/ssakib04/dhaka-open-world) found:

- Default branch `main` and all other remote heads listed below were at `813d15250997c8f55db18d0b7511e7185335bb8c` at the survey check with `git fetch` and `git ls-remote --heads origin` (2026-12-04, Asia/Dhaka). The later landing re-check is the next bullet that names `feature/gameplay`.
- That commit, authored by Cursor Agent, message “Bootstrap the Dhaka Open World repository,” sits on top of the earlier empty-README commit `aba363ccd28e96ad1063569a726ce4182313d182`.
- Remote heads at that SHA (all identical trees at the time of the check): `main`, `develop`, `feature/architecture`, `feature/audio`, `feature/city-geography`, `feature/environment`, `feature/gameplay`, `feature/missions`, `feature/npc-ai`, `feature/optimization`, `feature/vehicles`, `feature/world-generation`.
- The tree is documents plus placeholder directories. `ADR-0002` (Accepted, 2026-12-03) states that no game engine is selected and that engine project files stay out until a later ADR accepts an engine. GitHub `language` was `null` on the earlier repo metadata check.
- `docs/qa/README.md` and `tests/README.md` exist as placeholders. The QA placeholder says “No plans have been written yet.” The tests placeholder says there is no harness yet. Those statements were still true **on the remote** at the last `ls-remote` / `git show` check of `813d152`. This landing adds the plans and replaces that QA placeholder sentence with an index. `tests/README.md` is unchanged.
- A landing re-check (`git fetch origin`, then `git ls-remote --heads origin`, 2026-12-04 Asia/Dhaka) found the heads above still at `813d152`, except `feature/gameplay` at `a5ae059068bf58a0a124d7d500ea869e89cda315` (“Add Milestone 2 gameplay design docs.”). That commit is not on `develop` or `feature/optimization`. This plan was checked against the bootstrap documents at `813d152`, not against that unmerged branch.
- No GitHub Actions workflows were present when `list_workflows` was queried earlier on 2026-12-04 (before bootstrap). Workflows were not re-listed after bootstrap; the bootstrap tree contains no `.github/` path. Later commits on this branch add `qa-t0`, `qa-t1`, `qa-t2`, and `qa-t5`. A workflow file is not a green run. See `CI-TIERS.md`.
- `ARCHITECTURE.md` says performance budgets should be defined only after a playable prototype can be measured. `INTEGRATION_GUIDELINES.md` requires reviewed pull requests after bootstrap, forbids later direct pushes to `main`, and says tests must pass before merge once a harness exists.

This document is a **plan**. It is not evidence that any test layer, CI job, or performance run exists. Claims about tests, commits, or pushes must follow `HONESTY-RULES.md`. Per `ADR-0001`, these plans are not project decisions until the pull request that contains them is merged.

## 1. Purpose and scope

Dhaka Open World is an original, geographically accurate open-world action game set in Dhaka. The first playable area (vision, `ADR-0004`) is Mirpur 10, Mirpur 11, Pallabi, and Agargaon as one connected district.

This strategy defines:

- The test pyramid for a game repository
- A CI approach that prefers headless builds
- Definition of done
- A per-PR merge gate checklist, aligned with `INTEGRATION_GUIDELINES.md`

Out of scope for this role: changing files outside `docs/qa/` and `tests/`. Cross-cutting edits go through the path owner.

Until an engine and toolchain exist and can be run, runnable smoke or unit tests will not be invented just to show a green check. Scaffolding and standards come first; real tests are added when they can actually execute, and their output is recorded from those runs.

## 2. Test pyramid

Layers are listed from the base (fast, numerous, cheap) to the tip (slow, few, expensive). Every layer that can run headless in CI should do so.

```
        ┌─────────────────────┐
        │  Performance tests  │  few, hardware-sensitive, budgets in PERFORMANCE-BUDGET.md
        ├─────────────────────┤
        │ Automated playthrough│  boot, critical path, chunk stream, save, quit
        │        / smoke      │
        ├─────────────────────┤
        │    Integration      │  several systems, fixture level, no full playthrough
        ├─────────────────────┤
        │ Data-pipeline       │  map/chunk/asset/schema validators (first-class for open world)
        │    validation       │
        ├─────────────────────┤
        │       Unit          │  many, fast, no full engine boot
        └─────────────────────┘
```

Milestone fit (from `PROJECT_ROADMAP.md` / `DEVELOPMENT_BACKLOG.md`, which still have open TODOs for formal acceptance checks):

- **Milestone 2 (playable prototype):** smoke and integration should eventually cover real road geometry for the four-area opening district, a third-person player, and one drivable vehicle. Traffic AI, missions, police, and persistence are not part of that outcome. `PROJECT_ROADMAP.md` still has an open TODO to record those as explicit exclusions, and `ARCHITECTURE.md` still has an open TODO to list what the prototype excludes. They should not be required in the M2 smoke.
- **Milestone 3 (living city):** expand coverage to traffic, pedestrians, rickshaws/CNGs, vendors, audio, day/night, and weather once those systems exist. Density targets are still TODO in the backlog.
- **Milestone 4+:** missions, police, progression, save/load, then expansion and release polish.

### 2.1 Unit

- **What:** Isolated functions and components that do not need a full engine boot: math, serialization, config parsers, inventory or rule tables, AI utility functions, streaming bookkeeping, coordinate helpers.
- **When it applies:** As soon as the chosen engine or language has a unit-test runner. The runner is not selected until the engine ADR exists (examples only, not a decision: Google Test, Catch2, NUnit, Godot GUT, Unreal Automation).
- **Pass criteria (planned):** All unit tests in the changed area are green on the commit under review. New logic ships with tests, or the PR records an explicit waiver.
- **Current state:** Not runnable. No engine, language, or test runner is in the repository at `813d152`.

### 2.2 Data-pipeline validation

- **What:** Automated checks on content and generated data: chunk completeness, collision and navmesh presence, asset import rules, naming and schema, missing references, coordinate validity, asset size ceilings, and “catalogue row exists in `ASSET_SOURCES_AND_LICENSES.md` before geometry lands in `data/catalogue/`” (`ADR-0004`).
- **Why this layer is first-class:** In an open world, world data will likely outgrow code. Broken, unlicensed, or oversized data will fail play, legal review, or performance long before unit tests would catch it. Validators can start as soon as a data format exists, even before a playable build.
- **Pass criteria (planned):** Validators exit 0. Failures name the asset and the rule. Silent skips are a fail.
- **Current state:** `data/catalogue/` and `tools/worldgen/` contain only placeholder READMEs at `813d152`. Local workspace files under other agents’ folders are not repository deliverables until a verified commit contains them (see `DELIVERABLE-REVIEW-CHECKLIST.md`).

### 2.3 Integration

- **What:** Several systems booted together without a full playthrough: player movement against real roads, vehicle seating and driving, later chunk load/unload handoff, NPC spawn and navigation, UI-to-game-state, and (from Milestone 4) save/load.
- **When it applies:** After a headless or editor-test host can load a minimal fixture level, which requires an accepted engine ADR and a build.
- **Pass criteria (planned):** The fixture loads; asserted interfaces hold; no uncaught errors or obvious leaks across the fixture lifetime.

### 2.4 Automated playthrough / smoke

- **What:** Headless or lab boots of a real (or reduced) build. For Milestone 2, the intended critical path is: start the game, appear in the opening district, walk the third-person player, enter and drive the one vehicle on real roads through the four connected areas, quit cleanly. Later milestones add streaming stress, traffic, missions, save/load, and a short scripted playthrough.
- **When it applies:** After a packable build exists and can run without a human at the desk (true headless, offscreen, or a dedicated agent machine if the engine requires a display). A smoke runner is not the performance reference machine in `PERFORMANCE-BUDGET.md`.
- **Pass criteria (planned):** Boot-to-interactive within the agreed timeout; the smoke script completes; the process exits 0; no fatal or denylisted error logs; a crash is a fail. Formal M2 acceptance checks are still TODO in the backlog; this smoke description is a QA plan, not those missing checks.

### 2.5 Performance

- **What:** Repeatable runs against `config/perf/budgets.json` (30 fps at 1280×720, 15 minute heat-soak, one 3 GiB unified-memory cap, Godot Forward+ on the spike). The reference machine is the owner's MacBook Air M2 with 8 GB unified RAM. Metal is the Mac graphics API. Windows is not measured here.
- **When it applies:** After a measurable playable prototype exists, and for S-0 only as the spike scene. `ARCHITECTURE.md` on `develop` still says to define budgets only after a prototype can be measured. The JSON stays proposed until S-0 ratifies it.
- **Pass criteria (planned):** Metrics come from `tools/qa/perf_run` on that Mac, over the heat-soak, on a named commit, and are compared only after the budget is accepted. A free CI runner is not that machine. Headless and stub JSON is synthetic.
- **Honesty:** No measurement has been taken. Nothing here is an M2 or Windows performance claim. Profiling stays free (Godot monitors, Xcode Instruments, Metal HUD, `powermetrics`). See `HONESTY-RULES.md` and `S0-SPIKE-PLAN.md`.

### 2.6 Outside the automated pyramid (still required for release confidence)

- Exploratory and session play, usability, and art or direction reviews stay human and are not CI gates until automated.
- Provenance and licence review (`ASSET_SOURCES_AND_LICENSES.md`) is a release gate (Milestone 6) and a data-pipeline concern earlier.
- Platform or store certification is deferred until a target platform is chosen (roadmap Milestone 6 TODO).

## 3. CI approach (headless builds)

Workflows `qa-t0`, `qa-t1`, `qa-t2`, and `qa-t5` are described in `CI-TIERS.md`. They use free GitHub-hosted runners and a checksum-pinned Godot 4.7.2 editor. They are not evidence of a green check until a run for the commit is read. `game/project.godot` is skipped with a printed message while Gameplay has not added it. The S-0 spike is the project those Godot jobs run.

### 3.1 Principles

- Every pull request, and every update intended for `develop` or `main`, should receive an automated check. A green check is evidence. A missing workflow is not a pass.
- Prefer **headless or offscreen** execution so CI can boot the build without a player at the desk.
- If the chosen engine cannot run truly headless, document the minimum runner (display, or a dedicated lab). Do not claim “CI smoke passed” for a job that was skipped.
- Fail closed: a job that cannot start (missing license, missing artifacts, skipped because the runner cannot present a frame) is not a pass. Mark it skipped or failed, and say so in the PR.
- Performance numbers for the budgets are proposed for the owner’s MacBook Air M2. A free GitHub-hosted runner is not that laptop. Do not report a runner trace as an M2 result. Tools for that machine stay free (Xcode Instruments, the engine profiler). Do not add a paid profiler or a paid device lab.
- Cache compilers and packages. Do not cache test results as a substitute for a new run.
- Job logs must record the commit SHA, runner image, and (when relevant) quality preset and scene.

### 3.2 Planned pipeline stages

1. **Lint / format / static checks** — language-appropriate, once a stack exists.
2. **Unit tests** — headless, fast enough for every PR.
3. **Data-pipeline validation** — on changed data, plus a periodic full-world pass; include licence-register presence where catalogue files are added.
4. **Headless (or documented-lab) build** — produce an artifact from the PR commit.
5. **Integration and smoke** — boot that artifact; run the smoke script appropriate to the milestone.
6. **Perf smoke** — not a CI tier. The heat-soaked Mac run is T3, local only. Hosted runners do not compare against `PERFORMANCE-BUDGET.md`. Proposed numbers are not gates.

### 3.3 Branching (repo policy plus GTA-1 direction)

From `INTEGRATION_GUIDELINES.md` (verified in `813d152`):

- After bootstrap, changes reach shared branches through reviewed pull requests. Direct pushes to `main` are not allowed (forge protection is still a TODO).
- `develop` is the integration branch. `feature/optimization` is this role’s long-lived branch.
- Start new work from the current integration tip (`develop` once it is ahead of `main`; they still matched at `813d152` on the landing re-check).

From GTA-1: repository commits for this role go through a cloud agent onto `feature/optimization`, never directly onto `main`. This file is that landing.

## 4. Definition of done

A change is done only when all of the following are true, or explicitly waived with GTA-1 or the relevant path owner named in the PR:

1. The change does what the ticket or brief asked, **in the committed code or docs**, not only in a chat message. (`ADR-0001`: the repository is the source of truth.)
2. Relevant pyramid layers have **actually been run** on the change’s commit (or a clearly identified successor SHA), and the output is linked or pasted — once a harness exists. Until then, the author writes what they verified by hand, and the reviewer checks that statement (`INTEGRATION_GUIDELINES.md`). “Should pass” is not done.
3. New behaviour has coverage at the lowest layer that can catch a regression, or the PR records a written reason why not.
4. No new denylisted errors. No unexplained performance or memory regression against an **accepted** budget (proposed numbers are not gates). No measurement has been taken. The memory check is the single 3 GiB unified-memory cap, not a separate VRAM cap.
5. Docs this role owns (`docs/qa/`, `tests/`) are updated if the change alters how we test or measure.
6. The merge-gate checklist below is completed with evidence, not just ticks.
7. The change stays inside owned paths, or other path owners are included as required by `INTEGRATION_GUIDELINES.md`.

## 5. Per-PR merge gate checklist

Tick only what was verified. Point at evidence for each item. See `DELIVERABLE-REVIEW-CHECKLIST.md` and `HONESTY-RULES.md`. This checklist is meant to sit on top of `INTEGRATION_GUIDELINES.md`, not replace it.

**Identity and scope**

- [ ] PR is used (no direct push to `main`).
- [ ] PR targets the correct base (`develop` once it is the integration tip, unless GTA-1 or a later guideline says otherwise).
- [ ] Head SHA matches the commit that was built and tested (`git log`, `git ls-remote`, or `gh`).
- [ ] Diff stays within the author’s ownership, or out-of-scope files have the other path owners as authors or reviewers.

**Correctness**

- [ ] Until a harness exists: the PR states what was verified by hand, and that statement was checked.
- [ ] Once a harness exists: unit tests ran on this SHA (or a recorded rebase of it); a log is attached or a CI check is green **for that SHA**.
- [ ] Data-pipeline validators ran if data or schemas changed; new catalogue files have a register row.
- [ ] Integration and/or smoke ran if the change can affect boot, streaming, the player, vehicles, NPCs, save/load, or input (and those systems exist in the milestone under test).
- [ ] Bugs introduced by this change are filed with `BUG-REPORT-TEMPLATE.md`, or the change is blocked.

**Performance** (only after budgets are ratified and a harness exists)

- [ ] A heat-soaked `perf_run` JSON from the owner's MacBook Air M2 is attached, or a justified waiver is recorded. Stub and headless JSON do not tick this.
- [ ] The memory figure is the shared 3 GiB cap. No separate VRAM gate is applied.
- [ ] No unacknowledged breach of an accepted budget. Proposed figures are not gates. No measurement has been taken yet.

**Honesty and docs**

- [ ] The PR body does not claim tests, commits, or pushes that cannot be verified.
- [ ] Failures, skips, and unrun layers are named. They are not implied to have passed.

“CI is green” can be ticked only with a GitHub Actions URL for this SHA. A local run must include the command, the SHA, the machine, and the full output. Windows runner specs stay unverified until the T5 `runner-info` artifact is read.

## 6. Interim locations and naming

Godot 4.7.x is pending S-0, not a fully accepted ADR. What exists under `tests/` now:

- `tests/qa/` — pytest for perf_run schema and parsing (T1)
- `tests/spikes/s0/` — throwaway Godot spike
- `tests/engine_free/placeholder_test.c` — MSVC compile check until `libs/` exists

QA plans and budgets live under `docs/qa/`. The placeholder README’s “no plans yet” line is replaced by an index of these files.

Naming should describe behaviour (`ChunkStreamer_UnloadsBehindCamera`), not `test1`. Performance cases should name the scene or preset and the metric (`StreamHitch_p95_ms`). Pass or fail is the process exit code plus assertions. Screenshots and traces are evidence, not a substitute for a failed assertion.

## 7. Revision triggers

Revise this document when any of the following happen:

- ADR-001 leaves the pending state (S-0 passes or the engine choice is reopened)
- A recorded GitHub Actions run changes what `CI-TIERS.md` can say about a green check
- Formal Milestone 2 acceptance checks are written in the backlog or architecture docs
- The first real smoke or performance run is captured, including a sustained window on the owner’s MacBook Air M2
- The MacBook Air M2 configuration (panel size, unified memory, GPU core count) is read from the machine
- GTA-1 or `INTEGRATION_GUIDELINES.md` changes branch or gate policy
- Accepted budgets replace proposed ones in `PERFORMANCE-BUDGET.md`
