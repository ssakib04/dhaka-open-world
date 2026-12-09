# Dhaka Open World — NPC and Human Behaviour (v0.3, Godot-aligned)

**Status:** Draft v0.3, 2026-12-04 (Asia/Dhaka). They are in `docs/npc/`; not committed, pushed, or PR'd. v1 in `/workspace/dow-npc-docs/` is untouched. v0.2 text in this folder has been edited in place to fold in the Chief Architect's rulings on the 11 open questions.
**Owner:** NPC & Behaviour (`feature/npc-ai`). **Reports to:** GTA-1. **Peers:** Chief Architect, World Generation, Vehicle & Traffic, Gameplay, QA/Perf, Audio.
**Intended repo path:** `docs/npc/` (an allowed path for this role).

## 1. What v0.2 is

v1 was engine-agnostic and assumed a Mass/ECS-style engine. The Chief Architect has since chosen **Godot 4.7.x** (ADR-001: Owner-approved, pending spike S-0; re-opened if S-0 fails). v0.2 re-bases the whole set on that decision and on the Architect's contracts, budgets and module boundaries. It is still **design only**: no source, no build, no test, no measurement has been done by this role.

## 2. Sources read (read-only)

| Source | Ref | Status |
|---|---|---|
| `TECHNICAL_DECISIONS.md` (ADR-001..010, rev 3) | `feature/architecture` @ `57b2845` (PR #2, open) | Read in full |
| `ARCHITECTURE.md` (rev 2) | same | Read in full |
| `INTEGRATION_GUIDELINES.md` (rev 2) | same | Read in full |
| `docs/architecture/module-boundaries.md`, `coding-standards.md`, `dependency-graph.md` | same | Read |
| `develop` | `813d152` | Docs stubs only; `docs/npc/README.md` is a placeholder |
| `feature/npc-ai` | `f42bff1` | v1 docs in `docs/npc/` (PR #6, open); no code |

The Architect's documents are marked **DRAFT / Proposed** except ADR-001 (Owner-approved pending S-0) and ADR-009 (Owner decisions). Nothing here treats a Proposed item as final.

Other branches were glanced at only to spot conflicts (not read in depth, not authoritative for this design): `feature/world-generation` (a road-graph exporter at schema `dow-road-graph/1.1`), `feature/vehicles` (docs), `feature/optimization` (QA budget doc). See [08](08-dependencies-interfaces.md) §6.

## 3. Tag convention used in every file

- **[A]** stated in the Architect's documents (the source is named).
- **[Architect ruling]** decided by the Chief Architect on 2026-12-04 in reply to this role's 11 questions. Binding for planning; he said the rulings will also land in the next `feature/architecture` docs commit (SHA pending).
- **[P]** a proposal by this role, still unconfirmed (including items the Architect invited this role to propose in a PR for his review).
- **[Q]** an open question that the rulings did not close.

Interface and contract names are used exactly as the Architect spells them (`INpc`, `NpcLod`, `NpcIntent`, `ICrowdBudget`, `CrowdBudget`, `INpcFactory`, `IWorldQuery`, `ITrafficQuery`, `IVehicle`, `DowId`, `Vec3d`, `DowCoord`, event tags `Dow.<Module>.<Event>`).

## 4. Hard constraints honoured [A]

| Constraint | Source |
|---|---|
| Godot 4.7.x; GDScript glue; C++20 in `libs/` (engine-free) + GDExtension (godot-cpp) adapters for hot paths | ADR-001, ADR-002, ARCHITECTURE §3 |
| Dev machine MacBook Air M2, 8 GB, fanless (judge heat-soaked); demo ships on Mac and Windows | TECHNICAL_DECISIONS facts, ADR-010 |
| Free tools and assets only; free Git LFS only (no-LFS default, <= 2 GiB cap) | ADR-004, ADR-009 |
| 30 fps at 1280x720 internal, upscaled; frame 33.3 ms; game-thread logic total <= 8 ms | INTEGRATION_GUIDELINES §7 |
| **Crowd logic <= 1.5 ms for 460 pedestrians: <= 400 Statistical/Lite + <= 60 Animated + <= 8 Full** | INTEGRATION_GUIDELINES §7 |
| Own data-oriented simulation, struct-of-arrays, one MultiMesh per tile per archetype for Statistical/Lite | ADR-006, INTEGRATION_GUIDELINES §3.4 |
| Engine-free logic first (`libs/dow_npc_logic`), built against RoadGraph and WorldTile contracts | ADR-002, ARCHITECTURE §6 |
| No platform-specific APIs outside `libs/dow_core/platform/`; fixed-timestep sim; deterministic seeds | ADR-010 |
| Units SI; world CRS = local ENU metres, float64 in data and libs; engine axes converted only in `DowCoord` | ADR-007, INTEGRATION §2 |
| Only NPC spawns ambient pedestrians; NPCs enter vehicles only via `IVehicle::request_enter`; NPC must not drive vehicles | INTEGRATION §4, §3.4, ARCHITECTURE §5 |
| PRs go into `develop` only; nothing to `main` | INTEGRATION §1 |
| **My write paths:** `libs/dow_npc_logic/**`, `game/modules/npc/**`, `extensions/npc/**`, `game/assets/characters/**`, `docs/npc/**` | module-boundaries.md |

## 5. Index

| # | Document | Contents |
|---|----------|----------|
| 1 | [NPC architecture](01-npc-architecture.md) | Pure-logic lib + thin Godot adapter, SoA layout, tick model, repo layout, engine mapping |
| 2 | [Behavioural system](02-behavioural-system.md) | Archetypes, utility + task graphs, schedules, ambient activities, mapping to `NpcIntent` |
| 3 | [Pedestrian navigation](03-pedestrian-navigation.md) | Ped network derived from RoadGraph, informal crossing, markets, Godot nav role |
| 4 | [Crowd simulation and LOD](04-crowd-simulation-lod.md) | v1 five tiers mapped to ADR-006 tiers; Culled; **1.5 ms budget split** |
| 5 | [Pedestrian-vehicle interaction](05-pedestrian-vehicle-interaction.md) | Gap acceptance, weaving, rickshaw split, what Traffic must expose |
| 6 | [Perception model](06-perception-model.md) | Sight, hearing, memory, witness reports, event-bus wiring |
| 7 | [Police AI and wanted ladder](07-police-ai-wanted.md) | Gameplay pressure ladder, non-glorifying depiction, where it lives |
| 8 | [Dependencies and interfaces](08-dependencies-interfaces.md) | Exact Architect contracts, gaps, `contract-request` list, conflicts |
| 9 | [Milestones](09-milestones.md) | Engine-free-first plan aligned with S-0 and P0-P5 |
| — | [Contract-request drafts](contract-requests-DRAFT.md) | Ready-to-file issues; **not filed** |

## 6. What changed from v1 (short)

- Engine: UE5/Mass/ECS assumptions removed. Core is a **pure C++20 library** (`dow::npc`) in struct-of-arrays, with a thin GDExtension and GDScript glue. Rendering via MultiMesh.
- LOD: v1's five tiers (Hero, Simulated, Proxy, Flow, Culled) are mapped onto the Architect's four (**Full, Animated, Lite, Statistical**). **Culled** is not a tier; it is the absence of simulation plus a count debt.
- Budget: v1's placeholder caps (L0 <= 32, L1 <= 400, L2 <= 2,000) are replaced by <= 8 / <= 60 / <= 400 and a **1.5 ms split** (see [04](04-crowd-simulation-lod.md) §5).
- Interfaces: v1's invented names (`PedIntent`, `HailRequest`, `WantedState` as contracts, etc.) are retired. External surface is `INpc` / `NpcIntent` / `ICrowdBudget` / events. Everything else is labelled [P].
- Navigation: planning runs engine-free on a pedestrian network derived from RoadGraph; Godot navigation is an optional near-tier helper in the adapter only.
- Scope realism: the Architect's M2 is one 0.5 km x 0.5 km core with >= 60 Animated + >= 400 Statistical on foot plus one drivable vehicle. Police ladder, rickshaw hailing and most schedule depth are **post-M2** unless the Architect says otherwise.
- New: proposed repo layout under my paths, answered/open log, `contract-request` list.

## 7. Key decisions (v0.2)

1. `libs/dow_npc_logic` owns all simulation; adapters stay thin and are include-linted [A: ADR-002].
2. Statistical peds have **no per-person state**: a pedestrian slot's position is a pure function of segment, time and seed [P]. Lite is SoA walking a network edge. Animated adds avoidance, crossing and a thin utility loop. Full adds the whole behaviour, perception and interaction stack.
3. Fixed-timestep sim with round-robin cadence per tier; deterministic per-system seeds [A: ADR-010, ARCH §8] with cadence values [P].
4. The 1.5 ms is **engine-free logic plus adapter sync only** [Architect ruling]. It excludes engine animation evaluation, character physics and rendering. A separate Proposed line, **NPC animation + character physics <= 1.5 ms**, sits inside the shared 8 ms game-thread total; S-0 criterion C3 measures both. The split (0.15 director + 0.08 Statistical + 0.40 Lite + 0.30 Animated + 0.20 Full + 0.05 perception/events + 0.12 adapter sync + 0.20 reserve) is **accepted as Proposed** [Architect ruling].
5. Jaywalking and informal crossing are default behaviour; RoadGraph `crossings[].kind = none` and `mixed_zones` are the natural data hooks [A data, P interpretation].
6. Rickshaw pullers: Vehicle and Traffic owns the vehicle and its **driver entity**; NPC supplies the human behaviour layer through a **driver-behaviour interface** (covers pullers) [Architect ruling]. The interface itself is still [P] (see [05](05-pedestrian-vehicle-interaction.md) §7).
7. Police is an NPC archetype under `game/modules/npc` for M2; a separate module only if scope grows [Architect ruling]. Vehicle-borne police are requested from Traffic, never driven by NPC.
8. Depiction rules in [07](07-police-ai-wanted.md) are unchanged: detention-first, non-glorifying, no real-unit branding by default.

## 8. Answered (including Architect rulings of 2026-12-04)

| Question | Answer | Source |
|---|---|---|
| Engine, module layout, conventions | Godot 4.7.x, `libs/` + `extensions/` + `game/modules/`, namespace `dow::<module>`, public headers in `include/dow/` | ADR-001/002, coding-standards |
| Frame/memory budgets and peak count | Crowd logic 1.5 ms / 460 peds (<=400 Statistical/Lite, <=60 Animated, <=8 Full); game process <= 3 GB; draw calls <= 1,500; tris <= 2 M. **§7 stands; QA's "<= 50 visible" is a draft figure, to be aligned after S-0.** | INTEGRATION §7; **Architect ruling 11** |
| What the 1.5 ms includes | **Engine-free logic + adapter sync only.** Excludes engine animation evaluation, character physics and rendering. A separate Proposed line, "NPC animation + character physics <= 1.5 ms", is counted inside the shared 8 ms game-thread total. S-0 C3 measures both. The split in [04](04-crowd-simulation-lod.md) §5 is accepted as Proposed. | **Architect ruling 1** |
| `INpcFactory`, `NpcState.activity`, `CrowdBudget` | This role proposes concrete definitions in [01](01-npc-architecture.md) §9 and will put them in its PR for Architect review. | **Architect ruling 2** |
| `Seat` | Shared type, defined by the Architect in `libs/dow_core`: `Driver`, `FrontPassenger`, `Rear[n]`. **Do not redefine it.** | **Architect ruling 2** |
| Event tags | `Dow.Npc.<Event>` (e.g. `Dow.Npc.SawVehicle`). NPC publishes; Mission, Audio and Gameplay subscribe. The old `npc_saw_*` names are retired. A `contract-request` issue is drafted (not filed) in [contract-requests-DRAFT.md](contract-requests-DRAFT.md). | **Architect ruling 3** |
| Save interface | **`IDowSaveParticipant`** (INTEGRATION_GUIDELINES; Architect cites §6). `ISaveParticipant` is wrong. | **Architect ruling 4** |
| Sidewalk / POI / density data | File `contract-request` issues (drafted, not filed) for a `sidewalk` line class, a `poi` point layer with a `kind` registry (`tea_stall`, `school`, …), and an optional per-tile `density` grid. The Architect is leaving room for them in the tile schema. | **Architect ruling 5** |
| Approaching-vehicle query | `ITrafficQuery::vehicles_approaching(point, radius, horizon_s)` returns id, position, velocity, time-to-point; read-only, main-thread; owned by Vehicle. Signature to be agreed via `contract-request` (drafted, not filed). | **Architect ruling 6** |
| Police path; clock; player state | Police is an NPC archetype under `game/modules/npc` for M2 (own module only if scope grows). Gameplay owns the world clock (**time of day only in M2**) and player state as read-only `IWorldClock` and `IPlayerState`; Architect defines those headers in `libs/dow_core`. | **Architect ruling 7** |
| Rickshaw / driver split | Vehicle and Traffic owns the vehicle and its driver entity; NPC supplies the human behaviour layer through a driver-behaviour interface. This covers rickshaw pullers. | **Architect ruling 8** |
| CMake and tests | Architect owns root `CMakeLists.txt`, `cmake/` and `CMakePresets.json`. Each lib owns `libs/<lib>/CMakeLists.txt`, `mocks/` and `tests/`, discovered by CTest. QA owns cross-module tests and harnesses under `/tests/**`. | **Architect ruling 9** |
| Road-graph contract | **`dow-road-graph/1.1`**. The Architect's v0.1 is superseded. | **Architect ruling 10** |
| Single-player vs networked | Offline single player for M2 (relayed by GTA-1 from the Architect; not in the four docs this role originally read) | GTA-1 message |
| Units and frames | ENU metres, float64 in libs/data; `DowCoord` converts once | ADR-007 |
| Event bus owner | Gameplay owns; tags `Dow.<Module>.<Event>`; implemented in `libs/dow_core`, bridged to Godot signals | INTEGRATION §3.6 |
| Save policy | Deltas against generated world keyed by `DowId`/`tile_id`; each module owns a versioned section via `IDowSaveParticipant` | INTEGRATION; ruling 4 |
| Spawn ownership | Only NPC spawns ambient peds; Mission uses `INpcFactory` with `scripted=true` | INTEGRATION §4 |
| Real brands/landmarks, ODbL, free-only | Allowed / accepted / required | ADR-009 |

## 9. Still open

1. **Weather.** `IWorldClock` is time of day only in M2 [Architect ruling 7]. Who owns weather, and is there an M2 signal at all? [Q]
2. **`dow-road-graph/1.1` field catalog.** The contract *name* is settled; the Architect's written schema was not in the `57b2845` docs this role read (he will publish the rulings in a later architecture commit). Until that SHA is available, field-level use follows World Gen's 1.1 exporter, clearly labelled, and will be reconciled when the schema lands. [Q until the schema is readable]
3. **Driver-behaviour interface** — ownership is ruled; the C++ surface is still [P] (see [05](05-pedestrian-vehicle-interaction.md) §7).
4. **`INpcFactory` / `NpcState.activity` / `CrowdBudget`** — concrete proposals are in [01](01-npc-architecture.md) §9, still [P] until the Architect reviews the PR.
5. Godot `NavigationServer` versus library-authoritative navigation (not ruled). [Q]
6. Lite walk-cycle technique (vertex shader vs baked animation texture) — Environment Art. [Q]
7. Gameplay/GTA-1: wanted fail-flow (detention/release), whether weapons exist, real-uniform depiction. [Q]
8. The three `contract-request` issues in [contract-requests-DRAFT.md](contract-requests-DRAFT.md) are **drafts only and have not been filed.**

## 10. Honesty

Nothing in this set has been implemented, built, tested, benchmarked, committed or pushed by this role. Issues have not been filed. All millisecond, triangle and count figures that are tagged [P] are design allowances, not measurements. The 1.5 ms *split* is accepted as Proposed, not as a measured result.
