# INTEGRATION_GUIDELINES.md — Dhaka Open World
Status: **DRAFT / Proposed** · Rev 2, 2026-12-04 (M2 Air + free-only) · Owner: Chief Architect. All contracts versioned; breaking change ⇒ ADR + version bump.

## 1. Process
1. Branches: each role works on its own branch from `AGENT_RESPONSIBILITIES.md` (e.g. `feature/world-generation`, `feature/vehicles`, `feature/npc-ai`, `feature/gameplay`, `feature/optimization`); short topics `feature/<area>/<topic>`. Open PRs **into `develop`**; nothing merges to `main` without review (Owner decision). PR → CI T0–T2 green (free runners) → path-owner review → Architect review if `data/schemas/**` or any public interface (`libs/*/include/**`, `libs/dow_*_api/**`) changed.
2. Contract-first: change the schema/header + contract test **before** implementing producers/consumers. Consumers code against the schema fixtures in `/tests/fixtures/`.
3. Every PR states: contract impact (none/additive/breaking), commands run + results, perf impact.
4. Blocked on another agent? Open an issue labelled `contract-request` with the exact field/API needed, don't edit their paths.
5. Honesty rule: never claim committed/pushed/tested without log evidence.

## 2. Global conventions
Units SI (m, s, rad, kg); world CRS = local ENU metres, float64 (ADR-007); axes X=E, Y=N, Z=Up in data files (the Godot adapter converts to engine axes in one place, `DowCoord`); ids = `DowId` (uint64) plus optional `source_ref` string (`osm:way:123`); all files UTF-8 JSON with `schema_version` (semver) and `generator` {tool, version, git_sha}; timestamps ISO-8601 UTC; RNG seeds explicit.

## 3. Contracts (v0.1 — Proposed). JSON Schema files in `/data/schemas/`.

### 3.1 RoadGraph (`road_graph.v0.schema.json`; producer: World Generation; consumers: Traffic, NPC, Vehicle, Mission, QA)
```jsonc
{
  "schema_version": "0.1.0", "crs": {"type":"enu","origin_wgs84":[lon,lat,alt_m]},
  "nodes":   [{"id":1,"pos":[x,y,z],"kind":"intersection|roundabout|merge|end|signal|crossing","source_ref":"osm:node:1"}],
  "edges":   [{"id":10,"from":1,"to":2,"road_class":"motorway|trunk|primary|secondary|tertiary|residential|service|footway|rickshaw_lane",
               "oneway":true,"speed_limit_mps":11.1,"width_m":7.0,"surface":"asphalt|brick|dirt|concrete",
               "polyline":[[x,y,z],...],"elevated":false,"lanes":[ {"id":100,"index":0,"width_m":3.5,"allowed":["car","bus","cng","rickshaw","bike","ped"],"direction":"fwd|bwd"} ],
               "source_ref":"osm:way:9"}],
  "junctions":[{"node":1,"movements":[{"from_lane":100,"to_lane":205,"priority":"yield|stop|signal|free","signal_group":3}]}],
  "signals":  [{"node":1,"groups":[3],"cycle_s":90,"phases":[{"groups":[3],"green_s":30,"yellow_s":3}]}],
  "crossings":[{"id":50,"pos":[x,y,z],"kind":"zebra|signal|footbridge|none","across_edge":10}],
  "mixed_zones":[{"id":7,"polygon":[[x,y],...],"kind":"lane_free|market|terminal","density_hint":0.7}]
}
```
Invariants (tested): ids unique; edges reference existing nodes; lane `direction` consistent with edge; polylines in metres; graph connected per declared component; `mixed_zones` supports Dhaka's low-lane-discipline traffic. Consumers must ignore unknown fields; producers only add fields within a minor version.

### 3.2 WorldTile (`world_tile.v0.schema.json`; producer: World Generation; consumers: game/modules/world, Environment Art registry, Mission)
- Grid: square tiles, **256 m** (Proposed; tune at P1), index `(ix,iy)` from ENU origin; `tile_id = "t_{ix}_{iy}"`. The streaming unit loaded by `game/modules/world` is one tile; the streamer keeps a ring of tiles around the player (default radius 1 tile dense + 2 tiles low-detail; tune at S-0).
- Files: `data/tiles/manifest.json` (list of tiles, hashes, bounds, neighbour links, `schema_version`) and `data/tiles/t_{ix}_{iy}.json`:
```jsonc
{ "schema_version":"0.1.0","tile_id":"t_3_-2","bounds":[xmin,ymin,xmax,ymax],"content_hash":"sha256:…","input_hashes":{"geo":"…","roadgraph":"…"},
  "terrain":{"dem_ref":"…","base_z":2.1},
  "buildings":[{"id":…,"footprint":[[x,y],…],"height_m":18,"levels":6,"kit":"rcc_midrise_a","facing_deg":90,"source_ref":"osm:way:…"}],
  "props":[{"id":…,"type":"lamp_pole|tree|stall|signage","pos":[x,y,z],"yaw_rad":0,"variant":"…"}],
  "landuse":[{"polygon":[[x,y],…],"kind":"market|residential|park|water|…"}],
  "roads":{"edge_ids":[10,11]}, "pois":[{"id":…,"kind":"bus_stop|rickshaw_stand|shop","pos":[x,y,z]}] }
```
- `kit` / `type` values must exist in `game/assets/environment/registry.json` (Environment Art). Missing kit ⇒ importer uses a grey-box fallback and logs `[dow.world] WARNING`.
- Tiles are generated deterministically and **not committed**; the manifest hash is.

### 3.3 Vehicle interface (engine-free header `libs/dow_vehicle_api/include/dow/vehicle.h`; implemented in `extensions/vehicle` + `game/modules/vehicle`)
```cpp
namespace dow {
using DowId = uint64_t;
struct Vec3d { double x, y, z; };                          // ENU metres (ADR-007)
struct VehicleControl { float throttle, brake, steer; /* -1..1 */ bool handbrake; int8_t gear; /* -1 R, 0 N, 1.. */ };
struct VehicleState   { DowId id; Vec3d pos_enu; double yaw_rad; double speed_mps; float health01; VehicleLod lod; };
enum class VehicleLod { Kinematic, Simplified, FullPhysics };
class IVehicle { public:
  virtual ~IVehicle() = default;
  virtual DowId id() const = 0;
  virtual void set_control(const VehicleControl&) = 0;          // main thread
  virtual VehicleState state() const = 0;
  virtual bool request_enter(DowId agent, Seat seat) = 0;       // false if occupied
  virtual void exit(DowId agent) = 0;
  virtual void set_lod(VehicleLod) = 0;
};
class IVehicleFactory { public:
  virtual DowId spawn(const VehicleSpawn&) = 0;   // class_id, pos, yaw, controller = Player|Traffic|None, scripted
  virtual void  despawn(DowId) = 0; };
}
```
The Godot adapter exposes the same surface to GDScript as signals/methods on a `DowVehicle` node. Traffic **only** drives vehicles via `set_control` (or Kinematic-LOD pose updates through its own path-following), never via physics internals.
`ITrafficQuery` (Traffic → others): `signal_state(node_id, group_id)`, `nearest_lane(pos_enu, mode)`, `lead_vehicle(lane_id, s_m)`, `request_spawn_zone(...)`, `set_density(region, scalar)`.

### 3.4 NPC interface (`libs/dow_npc_logic/include/dow/npc.h`; adapters in `extensions/npc`, `game/modules/npc`)
```cpp
enum class NpcLod { Statistical, Lite, Animated, Full };   // ADR-006
struct NpcIntent { IntentKind kind; /* Walk, Wait, Cross, Flee, EnterVehicle, Interact, Idle */ Vec3d target_enu; DowId target_id; float urgency01; };
class INpc { public: virtual ~INpc() = default;
  virtual DowId id() const = 0;  virtual NpcLod lod() const = 0;
  virtual void push_intent(const NpcIntent&) = 0;     // Mission/Gameplay script NPCs through this
  virtual NpcState state() const = 0;                 // pos, velocity, activity, health01
  virtual void set_scripted(bool) = 0; };             // scripted NPCs are excluded from crowd recycling
class ICrowdBudget { public: virtual void set_budget(const CrowdBudget&) = 0; /* max per LOD, spawn radius, density multiplier per zone */ };
```
Perception events (`npc_saw_gunshot`, `npc_saw_crash`, …) are published on the event bus; NPC logic subscribes. NPCs enter vehicles only via `IVehicle::request_enter`. Statistical/Lite NPCs are data in struct-of-arrays owned by `dow_npc_logic`; rendering is one MultiMesh per tile per archetype.

### 3.5 Save data (`libs/dow_save`; schema `save.v0.schema.json`; owner Gameplay)
- Container: `SaveSlot` = header `{save_schema, game_version, world_manifest_hash, created_utc, playtime_s, thumbnail_ref}` + ordered **sections**, one per participant: `{"section":"vehicles","version":3,"payload":{…}}`. Format: JSON (dev) with optional zstd-compressed binary later.
- Participants implement `IDowSaveParticipant { SectionName(); CurrentVersion(); Serialize()->json; Deserialize(version,json); Migrate(from,to,json) }`. Each module owns and versions its own section; unknown sections are preserved on load/save.
- Save **deltas against generated world** (what the player/sim changed), keyed by `DowId`/`tile_id`, never full world state. Ids derived deterministically from `source_ref` + tile so they survive regeneration; if `world_manifest_hash` differs, run id-remap or warn.
- Rules: no engine pointers or absolute paths; positions ENU float64; migrations are pure functions with fixture tests (`tests/fixtures/saves/v*/`).

### 3.6 Event bus (Gameplay owns; string-tag addressed)
Event = `{tag, source_id, pos_enu, payload(json)}`. Tags namespaced `Dow.<Module>.<Event>` (e.g. `Dow.Vehicle.Crash`, `Dow.Mission.Started`). Audio, Mission, NPC, QA subscribe; publishers must not depend on subscribers. Implemented once in `libs/dow_core` (engine-free) and bridged to Godot signals.

### 3.7 World query (`IWorldQuery`, World Generation; `libs/dow_tile/include/dow/world_query.h`)
`ground_z(pos_enu)`, `raycast(...)`, `tile_for(pos_enu)`, `is_tile_loaded(tile_id)`, `nearest_road_edge(pos_enu)`, `land_use(pos_enu)`, `pois_near(kind, pos_enu, radius)`. Thread-safe reads; defined result (`Unknown`) for unloaded tiles; never blocks.

## 4. Spawn & lifecycle rules
Only Traffic spawns ambient vehicles; only NPC spawns ambient pedestrians; Mission requests *scripted* spawns through `IVehicleFactory` / `INpcFactory` with `scripted=true`. Every spawned entity has a `DowId`, an owner module and a despawn policy.

## 5. Error handling & versioning
Libs return `Result<T,Error>`; adapters log and degrade (grey-box, skip) rather than crash. Schema `major` bump = breaking; `minor` = additive; consumers reject higher major, accept higher minor. Each schema has fixtures in `/tests/fixtures/<contract>/` (valid + invalid) and a validator in `/tools/qa/validate_contracts.py`.

## 6. Test requirements per contract
RoadGraph/WorldTile: schema validation + invariants + determinism (same inputs ⇒ same `content_hash`). Vehicle/NPC: mock implementations in `/tests/mocks/` so Traffic/Mission are testable engine-free. Save: round-trip + migration fixtures. CI tiers T0–T2 mandatory on free runners (ADR-008); T3 perf is local.

## 7. Performance budgets (Proposed — for QA/Perf to ratify; target = **MacBook Air M2, fanless, 30 fps, 1280×720 internal render upscaled**; frame = 33.3 ms)
All numbers are **heat-soaked** (≥ 15 min continuous run) on the Owner's Mac; replace with S-0 measurements. Design margin: aim for 70 % of cold-run capacity because the Air throttles under sustained load (third-party tests show CPU/GPU losses of roughly 17–26 % after minutes; verify locally).

| Budget | Value (rev 2) | Rev 1 (superseded) |
|---|---|---|
| Frame time | ≤ 33.3 ms (30 fps); 99th percentile ≤ 40 ms | 33.3 ms |
| Internal resolution | 1280×720, upscaled (MetalFX/FSR-style per S-0) | 1080p |
| Game-thread logic total | ≤ 8 ms | ≤ 10 ms |
| GPU (Metal) | ≤ 20 ms | ≤ 20 ms (Lumen tier) |
| Safety margin (thermal) | ≥ 5 ms unallocated | — |
| Traffic logic | ≤ 1.0 ms for 60 simulated vehicles (≤ 12 with full mesh, ≤ 4 full physics) | 1.5 ms / 300 |
| Crowd logic | ≤ 1.5 ms for 460 pedestrians: **≤ 400 Statistical/Lite** + **≤ 60 Animated** + **≤ 8 Full** | 2.5 ms / 2,000 |
| Visible draw calls | ≤ 1,500 | — (proposed) |
| Visible triangles | ≤ 2 M (using LOD/imposters beyond 120 m) | — |
| View distance (dense) | 300 m dense core; low-detail tiles to 600 m | — |
| Tile streaming | ≤ 3 ms/frame amortised; no frame > 50 ms on tile load | ≤ 5 ms |
| Memory (game process) | **≤ 3 GB** (Owner's Mac has 8 GB unified RAM, confirmed; macOS + editor/tools share it; no ≥16 GB tier planned) | ≤ 10 GB RAM / 7 GB VRAM |
| Editor memory (M2-scale scene) | ≤ 3 GB | — |
| Tile size on disk (exported) | ≤ 8 MB per 256 m tile | ≤ 20 MB |
| Repo LFS usage | ≤ 2 GiB (free quota 10 GiB) | — |
| CI T0–T2 wall time | ≤ 10 min per PR on free runners | — |
QA/Perf owns `/config/perf/budgets.json`; the agent ratifies or changes these numbers after S-0.

**Windows:** budgets are set for the weakest target (8 GB M2 Air). Windows is verified by CI builds/tests (T5) and community-tester benchmark JSONs, not local measurement (TECHNICAL_DECISIONS.md ADR-010). Modules must not use platform-specific APIs outside `libs/dow_core/platform/`.
