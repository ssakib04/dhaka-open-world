# 01 — NPC architecture (Godot-aligned)

**Status:** Draft v0.3 (Architect rulings folded in). Tags: **[A]** Architect docs, **[Architect ruling]**, **[P]** still-unconfirmed proposal, **[Q]** still open.

## 1. Goals

Make Mirpur 10/11 feel inhabited inside a very tight budget: <= 1.5 ms of **engine-free crowd logic plus adapter sync** for 460 pedestrians (<= 400 Statistical/Lite, <= 60 Animated, <= 8 Full) on a fanless 8 GB M2 Air at 30 fps / 1280x720 [A: INTEGRATION §7; Architect ruling 1]. Engine animation evaluation, character physics and rendering are **outside** that 1.5 ms; a separate Proposed line, **NPC animation + character physics <= 1.5 ms**, is counted inside the shared 8 ms game-thread total, and S-0 criterion C3 measures both [Architect ruling 1]. The same code must also run on Windows (verified only by CI and community testers) [A: ADR-010]. Everything that is not rendering lives in an engine-free C++20 library so it can be unit-tested on free runners [A: ADR-002, ADR-008].

Non-goals here: final animation graphs, art, networking (offline single player for M2, relayed by GTA-1), engine module code.

## 2. Principles

1. **Pure logic, thin adapter** [A: ADR-002]. `libs/dow_npc_logic` has no engine headers and no `godot-cpp`. `extensions/npc` (GDExtension) and `game/modules/npc` (GDScript/scenes) only move data between the library and Godot, and are include-linted in CI [A].
2. **Simulate many, detail few** [A: ADR-006]. Four tiers: Statistical, Lite, Animated, Full.
3. **Struct-of-arrays, no allocation in hot loops** [A: coding-standards "Threading"]. Libs are thread-compatible; the default plan runs on the game thread.
4. **Fixed timestep, deterministic seeds** [A: ADR-010, ARCH §8]. Behaviour must not depend on frame rate. Per-system seeded RNG.
5. **Data over code** [A: ADR-005]. Archetypes, schedules and gap tables are JSON tables with `schema_version`.
6. **Contract-first** [A: INTEGRATION §1]. Public types live in `libs/dow_npc_logic/include/dow/` and need Architect review. Anything beyond `INpc` / `ICrowdBudget` that other teams must call is a [P] until accepted.

## 3. Layers (logic library)

```
Population director  (zone density x IWorldClock x ICrowdBudget; weather if later provided)
        |
  Tiering  (Statistical <-> Lite <-> Animated <-> Full, hysteresis)
        |
  Activity selection  (utility, schedules)   -- Animated/Full only
        |
  Task execution  (short task graphs)         -- Animated (thin) / Full
        |
  Navigation + steering  (ped network A*, edge follow, avoidance, crossing)
        |
  Perception + memory  (event bus stimuli, sight/hearing)   -- Full (+ cheap Animated)
        |
  Output buffers  (positions, headings, gait, tags)  -> adapter
```

Police AI is another role set on the same layers, plus a wanted-state component (see [07](07-police-ai-wanted.md)).

## 4. Data layout (struct-of-arrays) [P]

All ids are `DowId` (uint64) [A]. Positions are ENU metres as `Vec3d` (float64) [A: ADR-007]; at <= 460 agents the cost of double precision is negligible, so no tile-local float trick is needed.

```
LiteSoA      : id[], x[], y[], z[] (double), heading_rad[], speed_mps[],
               edge_id[], s_m[], dir[], archetype[], seed[], intent_kind[] ...
StatSegment  : segment_id, length_m, target_count, phase_seed, archetype_mix_id
AnimatedSoA  : LiteSoA fields + avoid_radius_m[], gait[], cross_state[], activity[],
               next_think_tick[], group_id[]
FullSoA      : AnimatedSoA fields + schedule_idx[], needs[], memory_ring[], stimulus_inbox[]
```

Naming follows the coding standards (`speed_mps`, `yaw_rad`) [A]. Field lists are illustrative [P]; the Architect fixes only `NpcState {pos, velocity, activity, health01}` loosely and `NpcIntent`.

**Statistical has no per-person state** [P]. A segment holds a target count and a seed. The position of slot `k` on segment `s` at time `t` is a pure function (hash of `(seed, k)` plus `speed * t` modulo the segment length, with a lateral offset), so it costs a handful of arithmetic ops per instance, is deterministic, and promotion to Lite just snapshots the slot's current position into a `LiteSoA` row.

## 5. Tick model [P, constraints from ADR-010]

- One **fixed sim tick** (proposal: 1/30 s, equal to the 30 fps frame; the adapter runs 0-2 ticks per rendered frame and interpolates). Decouples behaviour from frame rate as ADR-010 requires.
- **Round-robin cadence**: the director runs every tick; Lite entities update in 3 interleaved slices (each entity every 3rd tick, `dt = 0.1 s`); Animated movement every tick, utility "think" every ~6th tick (5 Hz) per entity, staggered; Full every tick with think at up to 10 Hz; Statistical segments every 3rd tick; flow/director replanning at 1-2 Hz.
- No wall-clock, no unseeded RNG, no unordered-container iteration in sim code (so identical inputs give identical outputs).
- Single-threaded by default. A worker-thread Lite update with double-buffered output is an option **after** S-0/T3 shows it is needed [P]; libs are thread-compatible [A].

These cadences are design values to be tuned against measurement; they are not measured.

## 6. Dual representation in Godot [P]

| Tier [A: ADR-006] | Godot representation | Notes |
|---|---|---|
| Statistical | MultiMesh instances (billboards / very low poly), one MultiMesh per tile per archetype [A: INTEGRATION §3.4] | Buffer filled by the extension from procedural positions |
| Lite | Same MultiMeshes; instance transforms from `LiteSoA` | No physics, no skeleton; walk cycle by vertex-shader or baked animation texture (art/shader decision [Q]) |
| Animated | Pooled skinned characters (skeleton + simple animation state), <= 60 | Transform driven by the library; no physics body required [A: "skinned, simple navigation"] |
| Full | Pooled characters with physics body, full animation, audio, interaction, <= 8 | "Full physics/behaviour near the player" [A] |

Promotion/demotion rebinds a library row to a pooled node (or releases it) and keeps the same `DowId`, archetype and presentation seed, so identity does not change. Hysteresis radii and a minimum dwell time prevent flicker [P].

## 7. Modules inside the library (logical) [P]

`core` (types, ids, rng, math), `population` (director, density, spawn/despawn), `lod` (tiering), `network` (ped network built from RoadGraph, A*), `steering` (edge-follow, separation, crossing), `behaviour` (utility, schedules, task graphs, activities), `perception` (stimuli, sight/hearing, memory, witness), `police` (wanted state, officer roles), `io` (INpc, ICrowdBudget, events, save section). Namespace `dow::npc` (sub-namespaces as needed) [A: coding-standards `dow::<module>`].

## 8. Proposed repo layout under my paths [P]

Matches the Architect's ownership table; no other paths touched. Build output (GDExtension binaries) is never committed [A].

```
libs/dow_npc_logic/
  CMakeLists.txt
  README.md                       # purpose, API, owner, budget, threading model [A: docs rule]
  include/dow/npc.h               # INpc, NpcLod, NpcIntent, NpcState, ICrowdBudget  [A path; Architect-reviewed]
  include/dow/npc/*.h             # additional public headers (e.g. events, factory)  [P; Architect-reviewed]
  src/{population,lod,network,steering,behaviour,perception,police,io}/*.cpp
  data/                           # archetype / schedule / gap tables (JSON, schema_version)  [P; schemas in data/schemas/** need Architect]
  tests/                          # engine-free unit + determinism tests; tests/bench for local microbenchmarks  [Architect ruling 9: each lib owns tests/, discovered by CTest]
  mocks/                          # this lib's mocks [Architect ruling 9]
extensions/npc/
  README.md  CMake/SCons for godot-cpp
  src/                            # thin classes: crowd manager node, MultiMesh buffer writer, pooled-character binder, DowCoord use
game/modules/npc/
  README.md
  scripts/*.gd                    # typed GDScript glue, no game rules
  scenes/*.tscn                   # small text scenes; character pool, debug overlay
  tests/                          # headless smoke scene for CI T2
game/assets/characters/
  README.md                       # provenance rule: every asset logged to ASSET_SOURCES_AND_LICENSES.md (Architect-owned; request via PR)
  meshes/ ...                     # small .glb under ADR-004 allow-list rules; free-licence or procedural only
docs/npc/
  README.md, 01..09 (this set)
```

[Architect ruling 9] The Architect owns the root `CMakeLists.txt`, `cmake/` and `CMakePresets.json`. This lib owns `libs/dow_npc_logic/CMakeLists.txt`, `mocks/` and `tests/`, discovered by CTest. QA owns cross-module tests and harnesses under `/tests/**`. CI wiring that lives outside this lib is the Architect's (root CMake) and QA's (workflows).

## 9. Public surface

### 9.1 Already defined [A]

`INpc` (`id`, `lod`, `push_intent`, `state`, `set_scripted`), `NpcLod {Statistical, Lite, Animated, Full}`, `NpcIntent {kind, target_enu, target_id, urgency01}` with `IntentKind {Walk, Wait, Cross, Flee, EnterVehicle, Interact, Idle}`, `ICrowdBudget::set_budget(const CrowdBudget&)`. `INpcFactory` is named in INTEGRATION §4 but was not defined; this role now proposes it below. Event tag style is `Dow.<Module>.<Event>` [A].

`Seat` is a **shared** type defined by the Architect in `libs/dow_core` as `Driver`, `FrontPassenger`, `Rear[n]`. **This role will not redefine it**; vehicle entry uses that type [Architect ruling 2].

`IWorldClock` (time of day only in M2) and `IPlayerState` are read-only interfaces owned by Gameplay; the Architect defines the headers in `libs/dow_core` [Architect ruling 7]. The adapter injects them into the library so tests can stub them.

### 9.2 Proposed types for the NPC PR (Architect will review) [P] [Architect ruling 2 invited these]

These go in `libs/dow_npc_logic/include/dow/npc.h` (or a reviewed sibling header). Names and fields are proposals.

```cpp
namespace dow {

// NpcState.activity — values used internally also map to IntentKind (02 §7).
enum class NpcActivity : uint16_t {
  None = 0,
  Traverse,           // -> IntentKind::Walk
  CrossCarriageway,   // -> Cross
  WaitAtStand,
  BrowseStall,
  Vend,
  Adda,
  Queue,
  Shelter,
  Watch,
  Chat,
  Rest,
  Flee,               // -> Flee
  Recede,             // -> Flee
  FollowGroup,        // -> Walk
  HailVehicle,
  EnterVehicle,       // -> EnterVehicle
  Interact,           // -> Interact
  Idle,               // -> Idle / Wait
  // Police archetype (M2 presence; full ladder is post-M2 — see 07)
  DirectTraffic,
  Patrol,
  ApproachAndQuestion,
  PursueOnFoot,
  SearchArea,
  HoldCheckpoint,
  EscortToDetention,
  StandDown
};

struct NpcState {                 // required fields as named by the Architect
  Vec3d       pos_enu;            // metres, ENU
  Vec3d       velocity_enu;       // m/s, ENU
  NpcActivity activity;
  float       health01;           // 0..1
  // additive, proposed:
  DowId       id;
  NpcLod      lod;
};

struct ZoneDensityMultiplier {
  DowId zone_id;                  // landuse / mixed_zone / tile zone
  float multiplier;               // 1.0 = default
};

struct CrowdBudget {              // matches the Architect's description: max per LOD, spawn radius, density multiplier per zone
  uint16_t max_statistical;       // Statistical + Lite combined must be <= 400 [A: §7]
  uint16_t max_lite;
  uint16_t max_animated;          // <= 60
  uint16_t max_full;              // <= 8
  float    spawn_radius_m;
  // density multipliers; empty means 1.0 everywhere. Container shape to follow coding standards.
  const ZoneDensityMultiplier* zone_multipliers;
  uint16_t zone_multiplier_count;
};

struct NpcSpawn {
  DowId  archetype_id;
  Vec3d  pos_enu;
  double yaw_rad;
  bool   scripted;                // if true, excluded from crowd recycling [A]
  NpcLod lod_min;                 // requested floor while in range; default Statistical
};

class INpcFactory {               // Mission / Gameplay scripted spawns [A: INTEGRATION §4]
public:
  virtual ~INpcFactory() = default;
  virtual DowId spawn(const NpcSpawn&) = 0;
  virtual void  despawn(DowId) = 0;
};

} // namespace dow
```

### 9.3 Events NPC publishes [Architect ruling 3]

Tags are `Dow.Npc.<Event>`. NPC publishes; Mission, Audio and Gameplay subscribe. The unofficial names `npc_saw_gunshot`, `npc_saw_crash` are **retired**. Proposed set (also listed in the drafted `contract-request`):

| Tag | Role |
|---|---|
| `Dow.Npc.SawVehicle` | perception output (Architect's example) |
| `Dow.Npc.SawCrash` | perception output (replaces `npc_saw_crash`) |
| `Dow.Npc.SawGunshot` | perception output (replaces `npc_saw_gunshot`); unused until weapons exist |
| `Dow.Npc.WitnessReport` | wanted / gameplay input |
| `Dow.Npc.CrossingClaimed` | Traffic yield hook |
| `Dow.Npc.WalkAlongKerb` | Traffic occupancy hook |
| `Dow.Npc.CrowdPulse` | recede / panic pulse |
| `Dow.Npc.HailRequest` | service-vehicle demand |
| `Dow.Npc.WantedChanged` | wanted-state publication (post-M2 ladder; M2 may omit) |
| `Dow.Npc.BackupRequest` / `RoadblockRequest` / `PursuitRequest` | police requests to Traffic (post-M2) |

A `contract-request` issue assigned to the Architect is drafted in [contract-requests-DRAFT.md](contract-requests-DRAFT.md) and has **not been filed**.

## 10. Observability and logging [A pattern, P names]

Stat counters under `dow_stat/npc/*` [A pattern]: `count_statistical`, `count_lite`, `count_animated`, `count_full`, `logic_ms_avg`, `logic_ms_p99`, `anim_phys_ms_avg` (the separate animation+physics budget), `promotions_per_s`, `path_fail`, `budget_overflow` [P names]. Log prefix `[dow.npc]`, none in hot loops [A].

## 11. Engine mapping (Godot, one engine, options for the hot spots)

v1 listed Unreal and Unity options side by side. That table is replaced by the Godot 4 mapping below. Mass/DOTS concepts map to Godot 4 as `MultiMeshInstance3D`, `NavigationServer3D` / `NavigationAgent3D`, GDExtension, `Node` / `Resource`, and signals.

| Concern | Choice | Godot 4 |
|---|---|---|
| Crowd storage | Own SoA (above); no ECS framework, no Mass [A: ADR-006] | Not Mass/DOTS. Statistical/Lite: `MultiMeshInstance3D` (one per tile per archetype). Animated/Full: pooled character nodes |
| Rendering | MultiMesh per tile per archetype (S/L), pooled skinned nodes (A/F) — **not** charged to the 1.5 ms logic budget [Architect ruling 1] | `MultiMeshInstance3D` for Statistical/Lite; pooled skinned `Node3D` characters for Animated/Full |
| GDExtension | godot-cpp, C++20; fills MultiMesh buffers directly [A: ADR-001 evidence]; adapter sync **is** inside the 1.5 ms | GDExtension (godot-cpp), C++20 |
| Navigation | Library A* on the ped network (all tiers); Godot NavigationServer only optional for Animated/Full local avoidance, decided at S-0 [P] [Q: not ruled] | `NavigationServer3D` / `NavigationAgent3D` optional for Animated/Full local avoidance only; library A* stays authoritative |
| Behaviour | Own utility + compact task-graph VM in the library; no Godot BT plugin dependency (free-only, engine-free) [P] | Library VM; presentation data is `Node` / `Resource` |
| Physics | Full tier only, kinematic body; no physics for Animated/Lite [A]. Charged to the separate "NPC animation + character physics <= 1.5 ms" line [Architect ruling 1] | Full-tier kinematic body on the character `Node` |
| Audio | Events to the Audio module via the bus, tags `Dow.Npc.<Event>` [Architect ruling 3] | Bus tags bridged to Godot signals |
| Clock / player | Read-only `IWorldClock`, `IPlayerState` from `dow_core` [Architect ruling 7] | Read-only interfaces from `dow_core`, injected by the adapter |
| Mass / DOTS concepts | Retired as the engine mapping [A: ADR-001, ADR-006] | `MultiMeshInstance3D`, `NavigationServer3D` / `NavigationAgent3D`, GDExtension, `Node` / `Resource`, signals |

## 12. Answered vs open

Answered: 1.5 ms scope; CMake / tests / mocks ownership; `Seat` location; clock and player-state owners; event-tag pattern; factory/activity/budget *invitation to propose* (definitions above, still [P] until reviewed).
Open: Lite animation technique (shader vs baked) with Environment Art [Q]; whether Godot navigation is used at all [Q]; weather [Q]; threading after S-0 [P].
