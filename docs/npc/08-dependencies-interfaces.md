# 08 — Dependencies and interfaces (Godot-aligned)

**Status:** Draft v0.3 (Architect rulings folded in). Tags: **[A]** Architect docs, **[Architect ruling]**, **[P]** still-unconfirmed proposal, **[Q]** still open. Names are used exactly as the Architect spells them. `contract-request` drafts are in [contract-requests-DRAFT.md](contract-requests-DRAFT.md) and have **not been filed**. This role does not edit other owners' paths.

Godot 4.7.x. NPC code lives only on these paths:

| Path | Role |
|---|---|
| `libs/dow_npc_logic` | C++20, engine-free simulation (`dow::npc`) |
| `extensions/npc` | GDExtension (godot-cpp) adapter |
| `game/modules/npc` | Godot module, GDScript glue, scenes |
| `game/assets/characters` | Character assets |
| `docs/npc` | This design set |

## 1. What the Architect defines for NPC [A] plus rulings

| Item | Definition (source) |
|---|---|
| `NpcLod` | `enum class NpcLod { Statistical, Lite, Animated, Full }` (INTEGRATION §3.4, ADR-006) |
| `NpcIntent` | `{ IntentKind kind; Vec3d target_enu; DowId target_id; float urgency01; }`, `IntentKind` = Walk, Wait, Cross, Flee, EnterVehicle, Interact, Idle |
| `INpc` | `id()`, `lod()`, `push_intent(const NpcIntent&)`, `state() -> NpcState` (pos, velocity, activity, health01), `set_scripted(bool)` (scripted NPCs excluded from crowd recycling) |
| `ICrowdBudget` | `set_budget(const CrowdBudget&)`: max per LOD, spawn radius, density multiplier per zone. **Concrete `CrowdBudget` fields are proposed in [01](01-npc-architecture.md) §9.2** [P, invited by Architect ruling 2] |
| `INpcFactory` | named in INTEGRATION §4 for Mission scripted spawns (`scripted=true`). **Concrete proposal in [01](01-npc-architecture.md) §9.2** [P, invited by ruling 2] |
| Header | `libs/dow_npc_logic/include/dow/npc.h` (C++20, engine-free). GDExtension adapter in `extensions/npc`. GDScript glue in `game/modules/npc`. Assets in `game/assets/characters` |
| Types | `DowId` (uint64), `Vec3d {double x,y,z}` ENU metres |
| `Seat` | Shared; Architect defines it in `libs/dow_core` as `Driver`, `FrontPassenger`, `Rear[n]`. **Do not redefine it.** [Architect ruling 2] |
| `IWorldClock`, `IPlayerState` | Read-only; Gameplay-owned; headers in `libs/dow_core`. Clock is time of day only in M2. [Architect ruling 7] |
| Event bus | `{tag, source_id, pos_enu, payload(json)}`, tags `Dow.<Module>.<Event>`; Gameplay owns; implemented in `libs/dow_core`. NPC emits `Dow.Npc.<Event>` and publishes; Mission, Audio and Gameplay subscribe [Architect ruling 3] |
| Save | **`IDowSaveParticipant`** [Architect ruling 4; `ISaveParticipant` is wrong] |
| Spawn rules | only NPC spawns ambient pedestrians; Mission uses factory with `scripted=true`; every entity has `DowId`, owner module, despawn policy |
| Vehicle entry | NPCs enter vehicles only via `IVehicle::request_enter(agent, Seat)` / `exit(agent)` |
| Driver split | Vehicle and Traffic owns the vehicle and its driver entity; NPC supplies the human behaviour layer through a driver-behaviour interface [Architect ruling 8] |
| Data | Road graph **`dow-road-graph/1.1`** [Architect ruling 10]; WorldTile (256 m) plus requested tile layers [ruling 5]; `IWorldQuery` |
| Rendering | Statistical/Lite are struct-of-arrays owned by `libs/dow_npc_logic`; **one `MultiMeshInstance3D` per tile per archetype**, filled by `extensions/npc` [A: ADR-006] |
| Budgets | Crowd **logic plus adapter sync** ≤ 1.5 ms for **460** pedestrians: at most **400** Lite/Statistical, at most **60** Animated, at most **8** Full [A: ADR-006, INTEGRATION §7]. Separate proposed "NPC animation + character physics ≤ 1.5 ms" inside the 8 ms game-thread total; S-0 C3 measures both [Architect rulings 1, 11] |
| CMake / tests | Architect owns root `CMakeLists.txt`, `cmake/`, `CMakePresets.json`. This lib owns `libs/dow_npc_logic/CMakeLists.txt`, `mocks/`, `tests/` (CTest). QA owns `/tests/**` [Architect ruling 9] |
| Process | PRs into `develop`; contract-first; every PR states contract impact, commands run + results, perf impact; Conventional Commits; no claim without evidence |

`VehicleSpawn` remains Vehicle-owned and is not defined here.

## 2. World Generation: what NPC consumes

### 2.1 Road graph [Architect ruling 10]

The contract is **`dow-road-graph/1.1`**. The Architect's v0.1 is superseded. See [03](03-pedestrian-navigation.md) §2 for how NPC will consume World Gen's 1.1 exporter until the official schema file is in the architecture commit. The `network` module hides field names behind one adapter.

`IWorldQuery` is unchanged: `ground_z`, `raycast`, `tile_for`, `is_tile_loaded`, `nearest_road_edge`, `land_use`, `pois_near(kind, pos, radius)`; thread-safe, `Unknown` for unloaded tiles, non-blocking [A].

### 2.2 Requested tile layers [Architect ruling 5]

File `contract-request` issues to the **Architect and World Gen** (drafted, not filed) for:

| Layer | Purpose |
|---|---|
| `sidewalk` line class | Explicit sidewalk / footway geometry |
| `poi` point layer with a `kind` registry (`tea_stall`, `school`, …) | Archetype anchors (adda, campus, police duty, etc.) |
| Optional per-tile `density` grid | Population director targets |

The Architect is leaving room for them in the tile schema. Until they ship, stopgaps are 1.1 `footpath_*` widths + derived kerb corridors, existing `props`/`pois`/`landuse`, and `ICrowdBudget` multipliers.

### 2.3 Still not covered [Q]

Runtime blockage-write API; pedestrian navmesh baking owner; standing water; indoor/doorway spawn pockets (derive from footprints and edges as a stopgap). Informal-seam convention depends on the official 1.1 schema.

## 3. Vehicle & Traffic: interfaces

Existing [A]: `IVehicle`, `IVehicleFactory`, `ITrafficQuery` (`signal_state`, `nearest_lane`, `lead_vehicle`, `request_spawn_zone`, `set_density`), `VehicleState`.

**[Architect ruling 6]** Add `ITrafficQuery::vehicles_approaching(point, radius, horizon_s)` returning id, position, velocity, time-to-point; **read-only, main-thread; owned by Vehicle**. Agree the signature via a `contract-request` to Vehicle (drafted, not filed). This role accepts the signature and will not invent a parallel query.

**[Architect ruling 8]** Vehicle and Traffic owns the vehicle and its driver entity; NPC supplies the human behaviour layer through a driver-behaviour interface (covers rickshaw pullers). The C++ surface is still [P] (sketch in [05](05-pedestrian-vehicle-interaction.md) §7).

**[Architect ruling 2]** `Seat` is in `libs/dow_core` (`Driver`, `FrontPassenger`, `Rear[n]`); do not redefine it.

Still requested [P], not ruled:

| # | Request | Note |
|---|---|---|
| 1 | Events `Dow.Vehicle.Horn`, brake, near-miss/strike (impulse ownership) | perception, reactions |
| 2 | Traffic subscribes to `Dow.Npc.CrossingClaimed`, `Dow.Npc.WalkAlongKerb`, `Dow.Npc.CrowdPulse` | yielding; tags are in the Architect event `contract-request` |
| 3 | Pedestrian signal groups in `signal_state` | signalised crossings |
| 4 | Hail/boarding: `Dow.Npc.HailRequest` + Traffic assignment | post-M2 |
| 5 | Police requests: `Dow.Npc.BackupRequest` / `RoadblockRequest` / `PursuitRequest` | post-M2 |
| 6 | Shared tables: vehicle class list, creep-speed threshold, priority vs a committed pedestrian stream | tuning |
| 7 | `IDriverBehaviour` C++ surface | ownership ruled; signature [P] |

## 4. Chief Architect — rulings received, remaining asks

Closed by the 2026-12-04 rulings (see README §7): 1.5 ms scope; invitation to propose `INpcFactory` / `NpcActivity` / `CrowdBudget` in the NPC PR; `Seat` in `dow_core`; `Dow.Npc.<Event>` publish/subscribe; `IDowSaveParticipant`; tile-layer `contract-request`s; `vehicles_approaching`; police as an M2 NPC archetype; `IWorldClock` / `IPlayerState`; CMake / `tests/` / `mocks/` ownership; `dow-road-graph/1.1`; 460 pedestrians, at most 400 Lite/Statistical, at most 60 Animated, at most 8 Full.

Still needed from the Architect (not new surprises):

1. Review of the proposed types in [01](01-npc-architecture.md) §9.2, and of additional public headers (`IDriverBehaviour`, event payload structs) in the NPC PR [P].
2. The official `dow-road-graph/1.1` schema file (SHA of the promised architecture commit) [Q until readable].
3. Headers `IWorldClock`, `IPlayerState`, and `Seat` in `libs/dow_core` when he publishes them.
4. Accept/comment on the drafted event-tag `contract-request` (not filed yet).
5. Weather owner, if any, beyond M2 time-of-day [Q].
6. `NavigationServer3D` / `NavigationAgent3D` versus library-authoritative navigation [Q].
7. S-0 C3 will measure both 1.5 ms lines; this role will provide the NPC load generator (milestone N-S0).

## 5. Save [A + Architect ruling 4]

[A] Save deltas against the generated world keyed by `DowId`/`tile_id`; each module owns a versioned section; ids derive deterministically from `source_ref` + tile; no engine pointers, absolute paths; positions ENU float64; migrations are pure functions with fixtures.

[P] NPC section `npc`, written through **`IDowSaveParticipant`** [Architect ruling 4], stores only: director seed and sim time, scripted NPCs (`set_scripted(true)`) with their pending intents, and (if kept in this section) wanted state. **Ambient pedestrians are not saved**: they are regenerated deterministically from seed + tile + `IWorldClock`. People who are not simulated, and Statistical slots, never have ids. Culled is not a tier.

## 6. Other branches (status after the rulings)

- `feature/world-generation`: `road_graph_export.py` already writes **`dow-road-graph/1.1`**. That contract name is now canonical [Architect ruling 10]. Field-level use follows the exporter until the official schema file is in the architecture commit; the `network` module hides field names behind one adapter.
- `feature/optimization` (PR #4): visible pedestrians <= 50 is a **draft figure**. **[Architect ruling 11]** §7 stands (460 simulated, at most 60 animated); the Architect is telling QA to align after S-0.
- `feature/vehicles`: proposes CNG auto-rickshaw as the first drivable vehicle (not an Architect decision). `vehicles_approaching` and the driver-behaviour split are the hand-off (rulings 6 and 8).

## 7. What NPC publishes (summary)

[A] `INpc`, `ICrowdBudget`, stat counters `dow_stat/npc/*`. [P, tags under Architect ruling 3] events `Dow.Npc.SawVehicle`, `Dow.Npc.SawCrash`, `Dow.Npc.SawGunshot`, `Dow.Npc.WitnessReport`, `Dow.Npc.CrossingClaimed`, `Dow.Npc.WalkAlongKerb`, `Dow.Npc.CrowdPulse`, `Dow.Npc.HailRequest`, `Dow.Npc.WantedChanged`, police requests (07 §7); an `IDowSaveParticipant` section; a debug overlay; proposed `INpcFactory` / `IDriverBehaviour`.

## 8. Answered vs open

Answered: see README §7 (the rulings).
Open: weather [Q]; official 1.1 schema file [Q until the architecture SHA is published]; `IDriverBehaviour` and the factory/activity/budget proposals still [P]; horn/strike events [Q]; Godot navigation [Q]; the three drafted issues are not yet filed.
