# Dhaka Open World — NPC and Human Behaviour

**Status:** In the repo at `docs/npc/`. Godot 4.7.x. Design for the NPC module; this folder is documentation, not engine code.
**Owner:** NPC & Behaviour (`feature/npc-ai`). **Reports to:** GTA-1. **Peers:** Chief Architect, World Generation, Vehicle & Traffic, Gameplay, QA/Perf, Audio.

## 1. Where the code lives

| Path | What it is |
|---|---|
| `libs/dow_npc_logic` | C++20 simulation. Engine-free: no Godot headers, no `godot-cpp` |
| `extensions/npc` | GDExtension adapter (godot-cpp). Moves buffers and transforms only |
| `game/modules/npc` | Godot module. GDScript glue, scenes, debug overlay |
| `game/assets/characters` | Character meshes and related assets |
| `docs/npc` | This design set |

Public C++ headers live in `libs/dow_npc_logic/include/dow/`. Namespace `dow::npc`.

## 2. Tiers and budget

ADR-006 defines four tiers. Culled is not a tier. INTEGRATION_GUIDELINES §7 sets the cap.

| Tier | Cap | Meaning (ADR-006) |
|---|---|---|
| Full | at most 8 | Full physics and behaviour near the player |
| Animated | at most 60 | Skinned character, simple navigation |
| Lite | shares the 400 with Statistical | Struct-of-arrays in C++, one MultiMesh, no physics |
| Statistical | shares the 400 with Lite | No per-person entity; counted per lane or sidewalk segment; MultiMesh billboards or low-poly instances |

**460 pedestrians in total** (at most 400 Lite/Statistical, at most 60 Animated, at most 8 Full). **Crowd logic plus adapter sync ≤ 1.5 ms.** Engine animation evaluation, character physics, and rendering sit outside that 1.5 ms. Detail, including the proposed split of the 1.5 ms, is in [04](04-crowd-simulation-lod.md).

## 3. Index

| # | Document | Contents |
|---|----------|----------|
| 1 | [NPC architecture](01-npc-architecture.md) | `libs/dow_npc_logic`, Godot adapter, SoA layout, tick model, repo layout |
| 2 | [Behavioural system](02-behavioural-system.md) | Archetypes, utility and task graphs, schedules, ambient activities, `NpcIntent` |
| 3 | [Pedestrian navigation](03-pedestrian-navigation.md) | Ped network from RoadGraph, informal crossing, markets, Godot navigation role |
| 4 | [Crowd simulation and LOD](04-crowd-simulation-lod.md) | ADR-006 tiers and the 1.5 ms logic-plus-adapter budget |
| 5 | [Pedestrian-vehicle interaction](05-pedestrian-vehicle-interaction.md) | Gap acceptance, weaving, rickshaw split, what Traffic must expose |
| 6 | [Perception model](06-perception-model.md) | Sight, hearing, memory, witness reports, event-bus wiring |
| 7 | [Police AI and wanted ladder](07-police-ai-wanted.md) | Gameplay pressure ladder, non-glorifying depiction, where it lives |
| 8 | [Dependencies and interfaces](08-dependencies-interfaces.md) | Architect contracts, gaps, `contract-request` list |
| 9 | [Milestones](09-milestones.md) | Engine-free-first plan aligned with S-0 and P0–P5 |
| — | [Contract-request drafts](contract-requests-DRAFT.md) | Ready-to-file issues; not filed |

## 4. Tag convention

- **[A]** stated in the Architect's documents (the source is named).
- **[Architect ruling]** decided by the Chief Architect on 2026-12-04. Binding for planning.
- **[P]** a proposal from this role, still unconfirmed.
- **[Q]** an open question.

Contract names are used as the Architect spells them (`INpc`, `NpcLod`, `NpcIntent`, `ICrowdBudget`, `CrowdBudget`, `INpcFactory`, `IWorldQuery`, `ITrafficQuery`, `IVehicle`, `DowId`, `Vec3d`, `DowCoord`, event tags `Dow.<Module>.<Event>`).

## 5. Decisions

1. `libs/dow_npc_logic` owns all simulation. `extensions/npc` and `game/modules/npc` stay thin and are include-linted [A: ADR-002].
2. Statistical pedestrians have no per-person state: a slot position is a pure function of segment, time, and seed [P]. Lite is a struct-of-arrays row on a network edge. Animated adds avoidance, crossing, and a thin utility loop. Full adds behaviour, perception, and interaction.
3. Fixed-timestep simulation, deterministic per-system seeds [A: ADR-010].
4. The 1.5 ms is engine-free logic plus adapter sync only [Architect ruling]. A separate proposed line, NPC animation plus character physics ≤ 1.5 ms, sits inside the shared 8 ms game-thread total.
5. Jaywalking and informal crossing are default behaviour.
6. Vehicle and Traffic owns the vehicle and its driver entity. NPC supplies human behaviour through a driver-behaviour interface, including rickshaw pullers [Architect ruling]. NPC does not drive vehicles.
7. Police is an NPC archetype under `game/modules/npc` for M2 [Architect ruling].
8. Depiction in [07](07-police-ai-wanted.md): detention-first, non-glorifying, no real-unit branding by default.

## 6. Hard constraints

| Constraint | Source |
|---|---|
| Godot 4.7.x; GDScript glue; C++20 in `libs/` (engine-free) plus GDExtension adapters | ADR-001, ADR-002 |
| MacBook Air M2, 8 GB, fanless, judged heat-soaked; demo ships on Mac and Windows | ADR-010 |
| Free tools and assets only | ADR-004, ADR-009 |
| 30 fps at 1280×720 internal; frame 33.3 ms; game-thread logic ≤ 8 ms | INTEGRATION_GUIDELINES §7 |
| Crowd logic ≤ 1.5 ms for 460 pedestrians | INTEGRATION_GUIDELINES §7, ADR-006 |
| Only NPC spawns ambient pedestrians; entry to vehicles only via `IVehicle::request_enter` | INTEGRATION §4, §3.4 |
| PRs go into `develop` only | INTEGRATION §1 |
| Write paths: `libs/dow_npc_logic/**`, `extensions/npc/**`, `game/modules/npc/**`, `game/assets/characters/**`, `docs/npc/**` | module-boundaries.md |

## 7. Rulings already in force

| Topic | Answer |
|---|---|
| Engine and layout | Godot 4.7.x. `libs/dow_npc_logic`, `extensions/npc`, `game/modules/npc` |
| Crowd cap | 1.5 ms logic plus adapter sync, 460 pedestrians (≤ 400 Statistical/Lite, ≤ 60 Animated, ≤ 8 Full) |
| What 1.5 ms includes | Engine-free logic and adapter sync. Animation evaluation, character physics, and rendering are outside it |
| `Seat` | Defined by the Architect in `libs/dow_core`: `Driver`, `FrontPassenger`, `Rear[n]`. Not redefined here |
| Events | `Dow.Npc.<Event>`. NPC publishes; Mission, Audio, and Gameplay subscribe |
| Save | `IDowSaveParticipant` |
| Clock and player | Read-only `IWorldClock` (time of day only in M2) and `IPlayerState`, headers in `libs/dow_core` |
| Police | NPC archetype under `game/modules/npc` for M2 |
| Road graph | `dow-road-graph/1.1` |
| Approaching vehicles | `ITrafficQuery::vehicles_approaching(point, radius, horizon_s)`, read-only, main thread, owned by Vehicle |
| CMake and tests | This lib owns `libs/dow_npc_logic/CMakeLists.txt`, `mocks/`, and `tests/`. QA owns `/tests/**` |

## 8. Still open

1. Who owns weather, and is there an M2 signal? `IWorldClock` is time of day only in M2. [Q]
2. Field catalog for `dow-road-graph/1.1` until the Architect publishes the schema. [Q]
3. C++ surface of the driver-behaviour interface. [P] See [05](05-pedestrian-vehicle-interaction.md) §7.
4. `INpcFactory`, `NpcState.activity`, and `CrowdBudget` field proposals in [01](01-npc-architecture.md) §9, until the Architect reviews them. [P]
5. `NavigationServer3D` / `NavigationAgent3D` versus library-authoritative navigation. [Q]
6. Lite walk cycle: vertex shader or baked animation texture. [Q]
7. Wanted fail-flow, whether weapons exist, real-uniform depiction. [Q]
8. The three `contract-request` drafts in [contract-requests-DRAFT.md](contract-requests-DRAFT.md) have not been filed.

Figures tagged [P], including the split of the 1.5 ms, are design allowances, not measurements.
