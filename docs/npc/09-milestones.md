# 09 — Milestones (engine-free logic first)

**Status:** Planning only (Architect rulings folded in). These milestones are not engine code. Contract-request issues have not been filed. Tags: **[A]** Architect docs, **[Architect ruling]**, **[P]** still-unconfirmed proposal, **[Q]** still open.

## 1. Alignment with the Architect's plan [A: ARCH §6]

Architect steps: **P0** (no engine: skeleton, schemas, `dow_core`, CI T0/T1, road graph + tile libs, Geo dataset) -> **S-0** spike (<= 2 weeks) -> **P1** Godot project, one tile -> **P2** road meshes, one drivable vehicle, lane-following traffic -> **P3** statistical/lite pedestrians on sidewalks, crossings, signals -> **P4** art, lighting, audio -> **P5** save/load + mission slice = **M2 done**. M2 target: 0.5 km x 0.5 km core around Mirpur 10 circle, on foot + one drivable vehicle, a crowd inside the ADR-006 cap of **460 pedestrians (at most 400 Lite/Statistical, at most 60 Animated, at most 8 Full)** with crowd logic plus adapter sync ≤ 1.5 ms. ARCHITECTURE §6 asks the core to show at least 60 Animated and at least 400 Statistical; that floor fills the 460 cap, so Full pedestrians are counted inside the 460 rather than added on top. Also ≥ 30 simulated vehicles, 30 fps at 1280x720 heat-soaked on the M2 Air, CI T0-T2 green. Rule: build nothing the next step does not consume.

NPC milestones (N-series) are mapped onto those steps. All pushes are PRs into `develop` from `feature/npc-ai` [A]; nothing here starts until the Architect's contracts relevant to the step are accepted.

## 2. Plan

### N0 - Contracts and skeleton (during P0; no engine)
- Review of this v0.2 set; accept/revise the `contract-request` list in 08.
- `libs/dow_npc_logic` skeleton under my path: this lib's `CMakeLists.txt` (root CMake is the Architect's [Architect ruling 9]), `include/dow/npc.h` with the Architect's `NpcLod`, `NpcIntent`, `INpc`, `ICrowdBudget`, plus the proposed `INpcFactory`, `NpcActivity`, `NpcState` and `CrowdBudget` from [01](01-npc-architecture.md) §9.2 for his review. `Seat` is only included from `dow_core`, never redefined [ruling 2]. README with threading model and budget [A rules].
- Engine-free unit tests and mocks under `libs/dow_npc_logic/tests/` and `libs/dow_npc_logic/mocks/`, discovered by CTest [Architect ruling 9]. Cross-module tests stay under QA's `/tests/**`.
- **Exit:** compiles on Linux x64 and macOS arm64 (T1) and Windows (T5 when enabled); no engine headers (include-lint).

### N1 - Network and Lite/Statistical cores (P0-P1, still engine-free)
- `network`: build `PedNetwork` from **`dow-road-graph/1.1`** fixtures (valid + invalid) [Architect ruling 10]; A* with caps. Fixture files for cross-module contract tests live under QA's `/tests/fixtures/`; this lib may also keep local fixtures under `libs/dow_npc_logic/tests/`.
- Statistical segment flow (pure slot function) and Lite SoA edge-follow; deterministic seeds; fixed tick.
- Director with density from `density_hint` + `ICrowdBudget`; cost-unit governor.
- Determinism tests (same inputs -> same buffers), invariants, golden outputs.
- Local engine-free microbenchmark (`tests/bench`) for relative regressions only; real numbers come from T3.
- **Exit:** a synthetic street fixture simulates 200 Lite + 200 Statistical with deterministic output; counters exposed.

### N-S0 - Support for the S-0 spike (Architect/QA-owned gate)
- Provide a standalone NPC load generator: 400 Statistical/Lite + 60 Animated stand-ins driving MultiMesh buffers, for S-0 criterion **C3**. C3 measures both the crowd-logic 1.5 ms (engine-free + adapter sync) and the separate Proposed NPC animation + character physics line (<= 1.5 ms), inside game-thread logic <= 8 ms, heat-soaked on the Owner's Mac [Architect ruling 1; A: ADR-001].
- Contribute only code under my paths; the Architect/QA own the spike and the measurement.
- **Exit:** the generator exists and can be pointed at by the S-0 harness. This role does not claim any measured result.

### N2 - Godot adapter (P1-P2)
- `extensions/npc` (godot-cpp): thin crowd manager node, MultiMesh buffer writer (one MultiMesh per tile per archetype), `DowCoord` conversion use, pooled-character binder. Adapter stays thin; no rules [A].
- `game/modules/npc`: typed GDScript glue, character pool scene, debug overlay, headless smoke scene for CI T2 (`godot --headless`) [A].
- `game/assets/characters`: 2-3 free-licence or procedural placeholder characters (Animated/Lite), provenance recorded via PR to `ASSET_SOURCES_AND_LICENSES.md` [A].
- **Exit:** T2 passes; peds walk sidewalks in a greybox tile; perf baseline recorded locally by QA/NPC (T3) [A].

### N3 - Sidewalks, crossings, signals (P3 = pedestrian milestone)
- Lite + Animated tiers, promotion/demotion with hysteresis; avoidance; crossings from **`dow-road-graph/1.1`** data; informal seams and gap acceptance via `ITrafficQuery::vehicles_approaching` when Vehicle lands it [Architect ruling 6], else the documented fallback. M2 police archetype under `game/modules/npc` [ruling 7]. Use `IWorldClock` / `IPlayerState` [ruling 7]. Sidewalk / `poi` / density tile layers if they have landed; otherwise stopgaps in [03](03-pedestrian-navigation.md).
- Archetypes v1 as data: commuters, shoppers, students (groups), vendors bound to `stall` props; tea-stall adda and pullers at stands if data exists.
- **Exit:** INTEGRATION §7 is measured in a T3 run: 460 simulated pedestrians (at most 400 Lite/Statistical, at most 60 Animated, at most 8 Full), crowd logic plus adapter sync ≤ 1.5 ms, and the separate animation/physics line ≤ 1.5 ms — or the shortfall is reported with numbers [Architect rulings 1, 11].

### N4 - Perception and Full tier (P4)
- Full tier (<= 8): utility + task graphs, perception, memory, interaction; events (`Dow.Npc.*`) as accepted; audio hooks via bus.
- Sensitivity pass on depiction (work, gathering times, class) before art lock.
- **Exit:** a player-facing street reads as lived-in; stat counters and overlays in place.

### N5 - Save and mission hooks (P5 = M2 done)
- `npc` save section (director seed/time, scripted NPCs, pending intents) via **`IDowSaveParticipant`** [Architect ruling 4]; migration fixtures.
- `INpc::push_intent` / `set_scripted` used by Mission for the 5-minute slice; `INpcFactory` as proposed in [01](01-npc-architecture.md) §9.2 and reviewed by the Architect.
- **Exit:** save/load round-trip tests; mission slice scripts NPCs.

### N6 - Post-M2 (outside the M2 cap and scope)
Full wanted ladder (07; M2 has the police **archetype** only [Architect ruling 7]), rickshaw hail/boarding, weather/Friday tables, festival hooks, advanced weaving, additional archetypes, optional worker-thread Lite update, optional `NavigationServer3D` / `NavigationAgent3D` helper in `extensions/npc`.

## 3. Risks (NPC view) [P]

| Risk | Mitigation |
|---|---|
| Official `dow-road-graph/1.1` schema file not yet in the architecture commit this role read | consume World Gen's 1.1 exporter behind one adapter; reconcile on the promised SHA |
| Missing sidewalk / `poi` / density tile layers | stopgaps in 03; `contract-request` drafts (not yet filed) |
| `vehicles_approaching` not yet in Vehicle's header | static fallback; weaker crossing realism; `contract-request` drafted, not filed |
| Thermal throttling on Air | heat-soaked numbers; reserve 0.20 ms; cost-unit governor |
| Windows performance unmeasured | portable rules, T5, scaling, tester JSONs [A: ADR-010] |
| Interface drift | contract-first PRs; consume only [A] items; adapter isolates input schema versions |

## 4. Out of scope (default)

Source on `main`; PRs by this draft; engine selection; dialogue trees; player-as-police; armed-escalation fantasy; corruption comedy; street-children roles; persistence of ambient pedestrians.

## 5. First questions still open after the rulings

1. Architect: review of [01](01-npc-architecture.md) §9.2 proposals; official 1.1 schema SHA; `IWorldClock` / `IPlayerState` / `Seat` headers in `dow_core`; weather owner; Godot navigation role; comment on the drafted event-tag issue (not filed).
2. World Gen + Architect: the sidewalk / `poi` / density `contract-request` (drafted, not filed).
3. Vehicle: agree `vehicles_approaching` (drafted, not filed); `IDriverBehaviour` surface; horn/strike events.
4. QA: align the draft "<= 50 visible" after S-0, per Architect ruling 11; use `/tests/**` only for cross-module harnesses.
5. GTA-1 / Gameplay: wanted fail-flow, weapons scope, real-uniform depiction, and whether any of the wanted ladder is pulled into M2 (default: no).
