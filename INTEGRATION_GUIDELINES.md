# INTEGRATION_GUIDELINES.md — Dhaka Open World
Status: **DRAFT / Proposed** · 2026-12-04 · Owner: Chief Architect. All contracts versioned; breaking change ⇒ ADR + version bump.

## 1. Process
1. Branches: owner works on `feature/<area>`; short topics `feature/<area>/<topic>`. Never push to `main`. PR → CI T0–T2 green → owner review → Architect review if `Data/schemas/**` or any `Public/` header changed.
2. Contract-first: change the schema/header + contract test **before** implementing producers/consumers. Consumers code against the schema fixtures in `/Tests/Fixtures/`.
3. Every PR states: contract impact (none/additive/breaking), commands run + results, perf impact.
4. Blocked on another agent? Open an issue labelled `contract-request` with the exact field/API needed, don't edit their paths.
5. Honesty rule: never claim committed/pushed/tested without log evidence.

## 2. Global conventions
Units SI (m, s, rad, kg); world CRS = local ENU metres, float64 (ADR-007); axes X=E, Y=N, Z=Up in data files; ids = `DowId` (uint64) plus optional `source_ref` string (`osm:way:123`); all files UTF-8 JSON with `schema_version` (semver) and `generator` {tool, version, git_sha}; timestamps ISO-8601 UTC; RNG seeds explicit.

## 3. Contracts (v0.1 — Proposed). JSON Schema files in `/Data/schemas/`.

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

### 3.2 WorldTile (`world_tile.v0.schema.json`; producer: World Generation; consumers: Plugins/DowWorld, Environment Art registry, Mission)
- Grid: square tiles, **256 m** (Proposed; tune at P1), index `(ix,iy)` from ENU origin; `tile_id = "t_{ix}_{iy}"`. A UE World Partition cell aligns to a whole number of tiles.
- Files: `Data/tiles/manifest.json` (list of tiles, hashes, bounds, neighbour links, `schema_version`) and `Data/tiles/t_{ix}_{iy}.json`:
```jsonc
{ "schema_version":"0.1.0","tile_id":"t_3_-2","bounds":[xmin,ymin,xmax,ymax],"content_hash":"sha256:…","input_hashes":{"geo":"…","roadgraph":"…"},
  "terrain":{"dem_ref":"…","base_z":2.1},
  "buildings":[{"id":…,"footprint":[[x,y],…],"height_m":18,"levels":6,"kit":"rcc_midrise_a","facing_deg":90,"source_ref":"osm:way:…"}],
  "props":[{"id":…,"type":"lamp_pole|tree|stall|signage","pos":[x,y,z],"yaw_rad":0,"variant":"…"}],
  "landuse":[{"polygon":[[x,y],…],"kind":"market|residential|park|water|…"}],
  "roads":{"edge_ids":[10,11]}, "pois":[{"id":…,"kind":"bus_stop|rickshaw_stand|shop","pos":[x,y,z]}] }
```
- `kit` / `type` values must exist in `Content/Dow/Environment/registry.json` (Environment Art). Missing kit ⇒ importer uses a grey-box fallback and logs `LogDowWorld: Warning`.
- Tiles are generated deterministically and **not committed**; the manifest hash is.

### 3.3 Vehicle interface (C++; `Plugins/DowVehicle/Source/DowVehicle/Public/IDowVehicle.h`)
```cpp
struct FDowVehicleControl { float Throttle; float Brake; float Steer; /* -1..1 */ bool bHandbrake; int8 Gear; /* -1 R,0 N,1.. */ };
struct FDowVehicleState   { FDowId Id; FVector64 PosEnu; double YawRad; double SpeedMps; FVector3f AngVel; float Health01; EDowVehicleLod Lod; };
class IDowVehicle { public:
  virtual FDowId GetId() const = 0;
  virtual void  SetControl(const FDowVehicleControl&) = 0;       // game thread
  virtual FDowVehicleState GetState() const = 0;
  virtual bool  RequestEnter(FDowId Agent, EDowSeat Seat) = 0;   // false if occupied
  virtual void  Exit(FDowId Agent) = 0;
  virtual void  SetLod(EDowVehicleLod) = 0;                      // Kinematic | Simplified | FullPhysics
};
class IDowVehicleFactory { virtual FDowId Spawn(const FDowVehicleSpawn&) = 0; /* class_id, pos, yaw, controller=Player|Traffic|None */ virtual void Despawn(FDowId)=0; };
```
Traffic **only** drives vehicles via `SetControl` (or Kinematic LOD pose set through `IDowTrafficQuery`-owned path-following), never via physics internals.
`IDowTrafficQuery` (Traffic → others): `GetSignalState(NodeId, GroupId)`, `FindNearestLane(PosEnu, Mode)`, `GetLeadVehicle(LaneId, S_m)`, `RequestSpawnZone(...)`, `SetDensity(Region, Scalar)`.

### 3.4 NPC interface (`Plugins/DowNPC/.../Public/IDowNpc.h`; Mass fragments in `DowNPC/Public/Fragments/`)
```cpp
enum class EDowNpcLod { Statistical, MassLite, Animated, FullActor };
struct FDowNpcIntent { EDowIntentKind Kind; /* Walk, Wait, Cross, Flee, Enter Vehicle, Interact, Idle */ FVector64 TargetEnu; FDowId TargetId; float Urgency01; };
class IDowNpc { public: virtual FDowId GetId() const=0; virtual EDowNpcLod GetLod() const=0;
  virtual void  PushIntent(const FDowNpcIntent&)=0;   // used by Mission/Gameplay to script NPCs
  virtual FDowNpcState GetState() const=0;            // pos, velocity, activity, health01
  virtual void  SetScripted(bool bScripted)=0; };     // scripted NPCs are excluded from crowd recycling
class IDowCrowdBudget { virtual void SetBudget(const FDowCrowdBudget&)=0; /* max per LOD, spawn radius, density multiplier per zone */ };
```
Perception events (`NpcSawGunshot`, `NpcSawCrash`, …) are published on the event bus; NPC logic subscribes. NPCs enter vehicles only via `IDowVehicle::RequestEnter`.

### 3.5 Save data (`Libs/dow_save`; schema `save.v0.schema.json`; owner Gameplay)
- Container: `SaveSlot` = header `{save_schema, game_version, world_manifest_hash, created_utc, playtime_s, thumbnail_ref}` + ordered **sections**, one per participant: `{"section":"vehicles","version":3,"payload":{…}}`. Format: JSON (dev) with optional zstd-compressed binary later.
- Participants implement `IDowSaveParticipant { SectionName(); CurrentVersion(); Serialize()->json; Deserialize(version,json); Migrate(from,to,json) }`. Each module owns and versions its own section; unknown sections are preserved on load/save.
- Save **deltas against generated world** (what the player/sim changed), keyed by `DowId`/`tile_id`, never full world state. Ids derived deterministically from `source_ref` + tile so they survive regeneration; if `world_manifest_hash` differs, run id-remap or warn.
- Rules: no engine pointers or absolute paths; positions ENU float64; migrations are pure functions with fixture tests (`Tests/Fixtures/saves/v*/`).

### 3.6 Event bus (Gameplay owns; `FGameplayTag`-addressed)
Event = `{tag, source_id, pos_enu, payload(json)}`. Tags namespaced `Dow.<Module>.<Event>` (e.g. `Dow.Vehicle.Crash`, `Dow.Mission.Started`). Audio, Mission, NPC, QA subscribe; publishers must not depend on subscribers.

### 3.7 World query (`IDowWorldQuery`, DowWorld)
`GetGroundZ(PosEnu)`, `RaycastWorld(...)`, `GetTileForPos`, `IsTileLoaded`, `FindNearestRoadEdge`, `GetLandUse`, `GetPoisNear(Kind, Pos, Radius)`. All thread-safe reads; must return defined results for unloaded tiles (`Unknown`), never block.

## 4. Spawn & lifecycle rules
Only Traffic spawns ambient vehicles; only NPC spawns ambient pedestrians; Mission requests *scripted* spawns through `IDowVehicleFactory` / `IDowNpcFactory` with `scripted=true`. Every spawned entity has a `DowId`, an owner module and a despawn policy.

## 5. Error handling & versioning
Libs return `Result<T,Error>`; adapters log and degrade (grey-box, skip) rather than crash. Schema `major` bump = breaking; `minor` = additive; consumers reject higher major, accept higher minor. Each schema has fixtures in `/Tests/Fixtures/<contract>/` (valid + invalid) and a validator in `/Tools/qa/validate_contracts.py`.

## 6. Test requirements per contract
RoadGraph/WorldTile: schema validation + invariants + determinism (same inputs ⇒ same `content_hash`). Vehicle/NPC: mock implementations in `/Tests/Mocks/` so Traffic/Mission can be tested engine-free. Save: round-trip + migration fixtures. CI T0–T2 mandatory.

## 7. Performance budgets (Proposed; target A1 hardware, 1080p, 30 fps = 33.3 ms)
| Budget | Value |
|---|---|
| Game thread total | ≤ 10 ms |
| Render thread / GPU | ≤ 20 ms (GPU), Lumen+Nanite tier; fallback tier ≤ 14 ms |
| Traffic (logic) | ≤ 1.5 ms for 300 simulated vehicles |
| Crowds (Mass) | ≤ 2.5 ms for 2,000 agents (Statistical+MassLite); ≤ 150 Animated, ≤ 30 FullActor |
| Full-physics vehicles | ≤ 12 simultaneous |
| Tile streaming hitch | ≤ 5 ms/frame amortised; no frame > 50 ms on tile load |
| RAM (game) | ≤ 10 GB; VRAM ≤ 7 GB on 8 GB card |
| Tile size on disk | ≤ 20 MB cooked per 256 m tile |
Budgets are numbers to be replaced by measurements from spike S-0; QA/Perf owns `/Config/perf/budgets.json`.
