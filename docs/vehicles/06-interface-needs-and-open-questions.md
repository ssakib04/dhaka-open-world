# 06 — Interface needs & open questions

Requests and proposals. Where the repository has already accepted a choice, that choice is stated here and is not re-opened. There is still no road-graph spec. [ADR-0002](../../TECHNICAL_DECISIONS.md) accepts that no engine is selected.

Already accepted:

- **No engine** ([ADR-0002](../../TECHNICAL_DECISIONS.md)). Notes under `docs/` stay engine-neutral. `Source/` and `Content/` are not in the tree until a later ADR allows project files.
- **This directory** is `docs/vehicles/` on `feature/vehicles` ([`AGENT_RESPONSIBILITIES.md`](../../AGENT_RESPONSIBILITIES.md)).
- **Opening area** ([ADR-0004](../../TECHNICAL_DECISIONS.md)): Mirpur 10, Mirpur 11, Pallabi, and Agargaon. Old Dhaka, Gulshan, Banani, and Uttara wait for Milestone 5.
- **Milestones** ([`PROJECT_ROADMAP.md`](../../PROJECT_ROADMAP.md)): Milestone 2 is real roads, a third-person player, and one drivable vehicle. Traffic is Milestone 3. Police, missions, and save/load are Milestone 4.
- **Reference game** ([ADR-0003](../../TECHNICAL_DECISIONS.md)): Grand Theft Auto VI is a quality bar only. Its brands, map, and assets are not sources.

Orchestrator decisions (2026-12-03). These close the questions they name:

- **Driving hand-off.** Gameplay owns on-foot control, interaction, and vehicle entry/exit (`IInteractable` / `IVehicleEntry`). Once the player is seated, Vehicles owns the driving controller and the vehicle camera hooks. The call that commits that is `HandOverInput`. The other entry methods are `RequestEnter`, `RequestExit`, `SuspendInput`, `ResumeInput`, and `ReleaseInput`, copied from Gameplay PR #1. The Milestone 2 test actor is `DowSandboxVehicle`. Details are in the entry-contract section below.
- **Traffic side.** Left-hand. Bangladesh drives on the left.
- **Era and BRT.** Present-day Dhaka. The opening area has no BRT. `bus_brt` stays a deferred catalog entry and is out of scope until a later area.
- **MRT Line-6.** The elevated viaduct runs through this area [S55]. World Gen's proposal, pending the Architect, is hand-authored obstacle polygons with clearance values. [S55] and that reply give no clearance metres, so the sample leaves them empty.
- **Names and marks.** Real brand names are allowed. On-screen marks for now are the brand name plus a generic or stylized mark. Real manufacturer logos remain an open owner decision.
- **Dev machine.** MacBook Air M2 (entry-level Apple Silicon laptop GPU, unified memory, no dedicated VRAM). Budget numbers in `02`, `04`, and `05` are unprofiled proposals for that machine. The engine is still unselected. The Architect has proposed Godot 4 rather than Unreal for this machine; that proposal is pending the owner's approval and is not an ADR.

## A. For the Chief Architect (id 2b4d0b4e-…)
Decisions still open:
1. **Engine & version** (still open under ADR-0002). The Architect has proposed Godot 4, rather than Unreal, for the Mac dev machine. That proposal is pending the owner's approval. Until an ADR accepts an engine, these interfaces stay free of engine types: no Unreal actor or interface type, and no Godot node type, in `IVehicleEntry`. Language and physics backend are still open. That choice fixes wheel-collider vs custom raycast solver, job availability for traffic, and determinism guarantees.
2. **Code layout, after an engine ADR.** `docs/vehicles/` is already the notes path. Proposed later names, only once project files are allowed: `/Source/Vehicles/`, `/Source/Traffic/`, `/Content/Vehicles/`. Confirm those names with the Chief Architect. Do not add them in a docs change.
3. **Coordinate system**: units (assume metres), up axis, coordinate handedness, world origin and floating-origin/rebasing policy for large worlds; world size. Traffic side is already decided: left-hand. That is separate from the engine's axis convention.
4. **Simulation loop**: fixed physics step is a proposal of 60 Hz for the MacBook Air M2, with a 30 Hz fallback before raising the full-physics count (`02`). Threading model, and whether AI/traffic runs in jobs, are still open. Frame budget proposal: ≤ 2.0 ms CPU for traffic and ≤ 8 full-physics vehicles (`04`). Unprofiled.
5. **Data format** for definitions (proposal: JSON/YAML `VehicleDef`, hot-reloadable), asset pipeline format (glTF/FBX), naming convention.
6. **Streaming model.** World Gen's proposal, pending the Architect: chunks of 256 m with a halo of at least 48 m; a junction polygon that touches a chunk is fully present in both neighbouring chunks; a boundary-crossing edge keeps the same stable int64 directed-edge id in both chunks. Junction ids are stable int64 too. Load/unload callbacks are still open. Details are in §B.
7. **Shipping platform** beyond the dev laptop is still open. The dev machine is a MacBook Air M2. Poly, texture, agent, and physics-step figures in `05` / `04` / `02` are proposals for that machine (entry-level Apple Silicon GPU, no dedicated VRAM).
8. **Input and camera — decided.** Names and signatures are Gameplay's, from PR #1 at `78127f2`: `RequestEnter`, `RequestExit`, `HandOverInput`, `SuspendInput`, `ResumeInput`, `ReleaseInput`. Seated look is handed-over input. The vehicle side writes the parked on-foot pawn's transform between `HandOverInput` and `ReleaseInput`. The Milestone 2 test actor is `DowSandboxVehicle`. The entry-contract section below is the copy this pack follows. The old proposal that Vehicles owns the driving controller from the start is withdrawn.
9. **Event bus / interfaces** to other systems: pedestrians, police/wanted, missions, audio, save/load, weather, damage VFX.
10. **Networking.** Milestone 2 is offline single-player (assumption). Determinism in `02` has to satisfy that assumption for Milestone 2. A later networked game is not decided here.
11. **Left-hand traffic — decided.** Bangladesh drives on the left. Directed edges and turns follow that. RHD vehicle layouts in the catalog (for example [S36]) match the rule.

## Entry contract (`IVehicleEntry`)

Copied from Gameplay's `docs/gameplay/interaction-and-vehicle-flow.md` on `feature/gameplay` at `78127f2` (PR #1). This section uses those names. It does not add methods and it does not use an engine type in a signature. `PlayerId` in that note is a stable id, not a raw pointer.

### `DowSandboxVehicle`

`DowSandboxVehicle` is the minimal drivable CNG-based test vehicle that implements `IInteractable` and `IVehicleEntry`. Gameplay's Milestone 2 task M2-7 depends on this actor. Gameplay does not build a stand-in driving controller or a stand-in vehicle camera for that test. The driving controller and the vehicle camera hooks on this actor start when `HandOverInput` returns and stop on `ReleaseInput`.

The name is engine-neutral. If an ADR later accepts Unreal, the type would be `ADowSandboxVehicle`. If an ADR accepts Godot, it would be a `DowSandboxVehicle` scene or class. Neither spelling is the contract. The contract is the method list below.

### Methods this pack implements

| Method | Signature and meaning, as written in PR #1 |
|---|---|
| `RequestEnter` | `RequestEnter(playerId, seat) -> EnterGrant \| EnterDenied`. Milestone 2 call: `RequestEnter(playerId, Seat.Driver)`. Reserves the seat. Does not hand input over. `EnterGrant` is `{ seatId, seatWorldPose, enterAnimHint }` and carries no camera profile. Denied reasons in that note: `Occupied`, `Locked`, `TooFast`, `Destroyed`, `Unavailable`. |
| `RequestExit` | `RequestExit(playerId, seatId, preferredSide) -> ExitGrant \| ExitDenied`. `preferredSide` is `Left`, `Right`, or `Auto`. Call `SuspendInput` first. `ExitGrant` is `{ worldPose, yaw, exitAnimHint }`. Denied reasons: `NoValidPoint`, `Busy`, `Destroyed`. |
| `HandOverInput` | `HandOverInput(playerId, seatId)`. Seated commit. When it returns, Vehicle owns the driving controller, driving input, seated look, and the vehicle camera hooks. Vehicle may simulate driving only after this returns. Until it returns, Vehicle must not simulate driving input and must not enable vehicle camera hooks. |
| `SuspendInput` | `SuspendInput(playerId)`. Pause, cutscene, or exit in progress. Vehicle zeros driving control and holds the camera hooks. The seat and the handoff remain. |
| `ResumeInput` | `ResumeInput(playerId)`. Exit was denied, or pause or cutscene ended, and the player is still seated. Vehicle still owns the driving controller and the camera hooks. |
| `ReleaseInput` | `ReleaseInput(playerId)`. Exit committed, or `ForceExit`. Vehicle drops the driving controller and the camera hooks. |

Seated look, the camera look input while the player is seated, is part of the input `HandOverInput` hands over. Gameplay keeps `ExitVehicle` and `Pause`. Those two are not part of the handover.

The vehicle side writes the parked on-foot pawn's transform between `HandOverInput` and `ReleaseInput`. Before `HandOverInput`, Player owns that transform. While seated, Vehicle owns it (attach, park, or hide). Inside `ReleaseInput`, Vehicle writes `ExitGrant.worldPose` once, then transform ownership returns to Player before `OnExitCommitted`.

PR #1 also names `CanEnter(playerId, seat) -> bool`, `CancelEnter(playerId)`, `GetSeatWorldPose(seatId)`, `OnExitCommitted(playerId)`, and `ForceExit(playerId, fallbackPose?)`. `DowSandboxVehicle` uses those names as written there. `CancelEnter` is illegal after `HandOverInput` without an exit. `MaxEnterSpeed` is still unset; this note does not pick a number. Gameplay does not write `ControlState`. After `HandOverInput`, the driving controller on `DowSandboxVehicle` fills throttle, brake, steer, handbrake, horn, and gear request from the devices it owns (`02`).

## B. For World Generation (id 18b7bba1-…): road graph requirements

The field list below is the export World Gen proposed after measuring the Mirpur 10 OSM box. It is a **proposal pending the Architect**, not an accepted ADR. Traffic in `04` reads these fields. `targetSpeed` is dropped; class speed defaults in `04` §4 are what agents use.

### B1. Entities
**Ids and manifest.** Directed-edge ids and junction ids are stable int64. The manifest carries `drivingSide: "left"`.
**Chunks.** 256 m chunks. Halo at least 48 m. A junction polygon that touches a chunk is stored in full in both neighbouring chunks. An edge that crosses a chunk boundary keeps the same directed-edge id in both chunks.
**Edge** (directed): `id` (int64), `fromNode`, `toNode`, `centerline` (3D polyline), `oneWay`, `roadClass`, `speedLimit` when a source has one (no `targetSpeed`), `surface`, `nominalLaneCount` only as a hint where a lanes tag exists. v1 width is not a profile along `s`. Each edge class has constant `widthL` and `widthR`: usable carriageway width, not lane width. Each has a provenance flag `widthL_src` and `widthR_src`. An optional per-edge `widthOverride` replaces those class constants on that edge when it is present. The reply does not list the provenance vocabulary and does not give class widths, so this note leaves both unset.
**Alleys.** Flagged by a width heuristic with `alley_src: heuristic`. Until real data exists, an alley allows only `cng_auto`, `cycle_rickshaw`, and `moto_125`. The reply does not state the width cutoff, so none is written here.
**Junction.** `id` (int64), polygon, `control` enum: `uncontrolled` (default; this replaces `none`), `give_way`, `stop`, `signal`, `police`, `roundabout`. `police` is hand-directed and is a hand-authored overlay, because OSM will not tag it.
**MRT-6.** Viaduct and piers are hand-authored obstacle polygons with clearance values. [S55] still has no clearance metres, pier size, or pier spacing. This note does not fill those values.
**POIs.** Snapped as `(edge, s, side)`. Turn restrictions, `give_way` features, and `traffic_calming` are still to come from World Gen; they are not in this v1 sample.
**Mirpur 10 OSM box, World Gen-reported for that box only** (not a city-wide figure, and not an `[SRC]`/`[EST]` from `07`): 146 vehicle ways; lanes tagged on 16%; maxspeed on 7.5%; width on 2.7%; surface tagged on 95%; 5 signals; 8 crossings; 5 bus stops; no median objects in OSM.

### B2. Behavioural semantics we need World Gen to respect
- **Lane-less reality.** Lane tags are sparse on the Mirpur 10 box (16% of vehicle ways, World Gen-reported for that box only). `nominalLaneCount` is a hint where the tag exists. Agents may still use any lateral offset inside `widthL`/`widthR` (`04`).
- **Alleys.** World Gen flags them with the width heuristic (`alley_src: heuristic`). Allowed classes until real data exists: CNG, cycle rickshaw, motorcycle.
- **Left-hand traffic** (project decision). The manifest field is `drivingSide: "left"`. Directed edges and connector turns follow it. The near turn is the left turn.
- **MRT Line-6** through Pallabi, Mirpur 11, Mirpur 10, and Agargaon is an elevated viaduct [S55], including the published run along the west side of Rokeya Sarani. In the graph it is hand-authored obstacle polygons with clearance values, not a surveyed cross-section from [S55].
- Connectivity: a junction polygon is whole in every chunk it touches; boundary edges do not change id.

### B3. Runtime API wanted from World Gen
- `QueryNearestEdge(position) → (edgeId, s, lateralOffset)`.
- `SampleEdge(edgeId, s) → position, tangent, bounds, surface`.
- `GetEdgesInRadius(position, r)`.
- Chunk events: `OnEdgeChunkLoaded/Unloaded(chunkId, edgeIds)`. Edge ids in those events are the stable int64 ids, identical on both sides of a boundary.
- Optional dynamic changes: road closures, construction, waterlogging.
- Still to come from World Gen, not in the v1 sample: turn restrictions, `give_way` features, and `traffic_calming`.

### B4. Proposed minimal graph JSON
Proposal pending the Architect. Widths, chainage, and clearance are null because the World Gen reply did not give those metres. Sample ids are int64-shaped placeholders, not OSM ids. `control: "uncontrolled"` replaces the old `none`.
```jsonc
{ "version": 1,
  "manifest": { "drivingSide": "left", "chunkM": 256, "haloMinM": 48 },
  "classWidths": {
    "arterial": { "widthL": null, "widthR": null, "widthL_src": null, "widthR_src": null }
  },
  "edges": [
    { "id": 101, "from": 5, "to": 8, "class": "arterial", "oneWay": false,
      "centerline": [[x,y,z], ...],
      "widthOverride": null,
      "nominalLanes": null, "speedLimitKph": null, "surface": null },
    { "id": 220, "from": 8, "to": 11, "class": "alley", "oneWay": true,
      "centerline": [[x,y,z], ...], "alley_src": "heuristic",
      "allowedClasses": ["cng_auto", "cycle_rickshaw", "moto_125"],
      "widthOverride": null }
  ],
  "nodes": [
    { "id": 5, "polygon": [[x,y],...], "control": "uncontrolled",
      "connectors": [ {"from": 101, "to": 203, "path": [[x,y,z],...] } ] },
    { "id": 8, "polygon": [[x,y],...], "control": "police", "connectors": [] }
  ],
  "obstacles": [
    { "kind": "mrt6_viaduct", "polygon": [[x,y],...], "clearanceM": null },
    { "kind": "mrt6_pier", "polygon": [[x,y],...], "clearanceM": null }
  ],
  "poi": [ { "type": "bus_stop", "edge": 101, "s": null, "side": "left" } ] }
```
`police` on node 8 is the hand-authored overlay. `obstacles` are the hand-authored MRT-6 viaduct and pier polygons; `clearanceM: null` means the reply did not include a clearance number. A POI is snapped as `(edge, s, side)`. `widthL` / `widthR` are usable carriageway widths for that class, not lane widths. `widthOverride` is this sample's name for the optional per-edge override. `chunkM` and `haloMinM` hold the 256 m chunk and the minimum 48 m halo. World Gen named `drivingSide`, `widthL`, `widthR`, `widthL_src`, `widthR_src`, `alley_src`, the control enum, and the POI triple. The other keys above are labels for that proposal, pending the Architect.

## C. For GTA-1 (orchestrator)
1. **Era — decided:** present-day Dhaka. The opening area has no BRT. `bus_brt` (the never-bought 18 m fleet [S19,S20,S22]) stays a deferred catalog entry, out of scope until a later area. MRT Line-6 is in service through this area [S55] and is a viaduct constraint, not a road vehicle.
2. **Map scope for the prototype is decided:** Mirpur 10, Mirpur 11, Pallabi, and Agargaon ([ADR-0004](../../TECHNICAL_DECISIONS.md)). Vehicle mix, road widths, junction types, and MRT pier positions *inside those four places* still need Geo / World Gen research. Old Dhaka, Gulshan/Banani, and anything past this area wait for Milestone 5.
3. **Rating/content boundaries**: pedestrians/riders injuries, fire (CNG), crash gore, police interaction → affects damage and passenger-ejection mechanics.
4. **First drivable vehicle**: the roadmap requires one drivable vehicle in Milestone 2 and does not name it. This pack recommends the CNG auto-rickshaw, with Toyota Premio/Allion as a replacement fallback (`03`). Confirm or reject that recommendation.
5. **Licensing / asset sourcing**: who produces models (hand-made, purchased, AI-assisted) is still open. **Brand names are allowed** (Bajaj, Toyota, Tata, Ashok Leyland, and the other names in `01`). **Logos:** use the brand name plus a generic or stylized mark for now. Real manufacturer logos remain an open owner decision. ADR-0003 still forbids copying the reference game.
6. **Milestone boundaries are already in [`PROJECT_ROADMAP.md`](../../PROJECT_ROADMAP.md).** Milestone 2 is one drivable vehicle (this pack recommends the CNG). Traffic AI in `04` is Milestone 3 work. The T-M* labels in `04` §12 are an internal build order, not a roadmap change. Police response is Milestone 4.
7. **Difficulty/realism**: traffic law compliance defaults (signals 0.5 default [TUNE]).
8. **Persistent data to keep out of the repo**: none identified.

## D. Data gaps I could not close (honest list)
- Official turning radius for Bajaj RE 4S CNG (not on the pages I saw) — [EST] used.
- Dimensions/mass/power for actual leguna bodies, double-decker W/H, articulated bus length/mass, truck body lengths, Axio official Toyota spec (only secondary site) — flagged TBD/[EST].
- Real Dhaka on-road vehicle-count composition (only trip shares found) and headway/gap-acceptance numbers for Dhaka.
- Colour schemes/liveries for CNG and buses; Dhaka-specific door/cage designs — need photo references.
- Gearbox ratios for the RE 4S.
- Several vendor pages were only seen as search snippets (see `07-sources.md` status column).
- MRT Line-6 clearance metres, pier size, and pier spacing. [S55] does not give them. The World Gen proposal is hand-authored obstacle polygons with clearance values, and this reply did not include the numbers, so the sample leaves `clearanceM` null.
- Nothing was tested (no code, no engine). The performance and handling numbers are design targets/estimates, and my point-mass acceleration/top-speed figures come from a quick Python calculation of my own assumptions, not a simulation of the real vehicle.
