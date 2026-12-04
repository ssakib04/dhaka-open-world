# 06 — Interface needs & open questions

Requests and proposals. Where the repository has already accepted a choice, that choice is stated here and is not re-opened. There is still no road-graph spec. [ADR-0002](../../TECHNICAL_DECISIONS.md) accepts that no engine is selected.

Already accepted:

- **Engine, for planning.** Godot 4.7.x, exact patch pinned at spike S-0. ADR-001 on `feature/architecture` `57b2845` (PR #2, open) is Accepted-by-Owner pending S-0 [S56]. Not UE5: no Chaos Vehicles, no Mass, no `IDowVehicle.h`. ADR-0002 on `develop` still says no engine is selected. This pack follows ADR-001 and records that it is not fully Accepted, and not merged, until S-0 passes.
- **This directory** is `docs/vehicles/` on `feature/vehicles` ([`AGENT_RESPONSIBILITIES.md`](../../AGENT_RESPONSIBILITIES.md)).
- **Opening area** ([ADR-0004](../../TECHNICAL_DECISIONS.md)): Mirpur 10, Mirpur 11, Pallabi, and Agargaon. Old Dhaka, Gulshan, Banani, and Uttara wait for Milestone 5.
- **Milestones** ([`PROJECT_ROADMAP.md`](../../PROJECT_ROADMAP.md)): Milestone 2 is real roads, a third-person player, and one drivable vehicle. Traffic is Milestone 3. Police, missions, and save/load are Milestone 4.
- **Reference game** ([ADR-0003](../../TECHNICAL_DECISIONS.md)): Grand Theft Auto VI is a quality bar only. Its brands, map, and assets are not sources.

Orchestrator decisions (2026-12-03). These close the questions they name:

- **Driving hand-off.** Gameplay owns on-foot control, interaction, and vehicle entry/exit (`IInteractable` / `IVehicleEntry`). Once the player is seated, Vehicles owns the driving controller and the vehicle camera hooks. The call that commits that is `HandOverInput`. The other entry methods are `RequestEnter`, `RequestExit`, `SuspendInput`, `ResumeInput`, and `ReleaseInput`, copied from Gameplay PR #1. The Milestone 2 test actor is `DowSandboxVehicle`. Details are in the entry-contract section below.
- **Traffic side.** Left-hand. Bangladesh drives on the left.
- **Era and BRT.** Present-day Dhaka. The opening area has no BRT. `bus_brt` stays a deferred catalog entry and is out of scope until a later area.
- **MRT Line-6.** The elevated viaduct runs through this area [S55]. Clearance metres and pier dimensions are Geo Researcher data. A request was sent to the Geo Researcher. No values have come back. `clearance_m` and pier size stay empty. Unverified clearance is not used for blocking [S57].
- **Names and marks.** Real brand names are allowed. On-screen marks for now are the brand name plus a generic or stylized mark. Real manufacturer logos remain an open owner decision.
- **Dev machine and budget** [S56]. MacBook Air M2, 8 GB unified RAM, the only machine. Free tools only. Demo ships on Mac and Windows. Frame target: 30 fps at 1280×720 internal, upscaled. Traffic logic ≤ 1.0 ms for 60 simulated vehicles, ≤ 12 with a full mesh, ≤ 4 full physics (Godot physics; Jolt maturity in 4.7 **[unverified]**). Far vehicles are kinematic lane-following. Windows frame time is not measured on this machine (ADR-010).

## A. For the Chief Architect (id 2b4d0b4e-…)
Decisions still open:
1. **Engine.** Godot 4.7.x, pending S-0 [S56]. The player hand-off stays `IVehicleEntry` [S58]. Godot terms used here are the ones the Architect named (`DowVehicle`, `Camera3D`, `DowCoord`, GDExtension, `VehicleLod`) plus this ruling. Physics for the four full-physics vehicles is Godot physics at 60 Hz (Proposed; S-0 verifies). Jolt in 4.7 is **[unverified]**.
2. **Code layout, after an engine ADR.** `docs/vehicles/` is already the notes path. Proposed later names, only once project files are allowed: `/Source/Vehicles/`, `/Source/Traffic/`, `/Content/Vehicles/`. Confirm those names with the Chief Architect. Do not add them in a docs change.
3. **Coordinate system**: units (assume metres), up axis, coordinate handedness, world origin and floating-origin/rebasing policy for large worlds; world size. Traffic side is already decided: left-hand. That is separate from the engine's axis convention.
4. **Simulation loop.** Frame budget is 33.3 ms (30 fps). Traffic logic ≤ 1.0 ms for 60 simulated vehicles (`04`). **Architect ruling, to land in the next `feature/architecture` docs commit (SHA to follow):** engine physics 60 Hz, `max_physics_steps_per_frame` 4, set by Gameplay in `project.godot`. Engine-free AI/traffic decisions are fixed at 20 Hz, poses interpolated, and every lib takes `dt` explicitly. If 60 Hz vehicle physics blows the logic budget at S-0, near vehicles keep 60 Hz and the rest go kinematic at 20 Hz. Proposed; S-0 verifies. Whether the 20 Hz step runs in a job is still open. `IVehicle::set_control` stays the AI path.
5. **Data format** for definitions (proposal: JSON/YAML `VehicleDef`, hot-reloadable), asset pipeline format (glTF/FBX), naming convention.
6. **Streaming.** Schema 1.1 [S57]: 256 m chunks, 48 m halo, stable int64 ids, the same edge id on both sides of a boundary, full junction polygons in every chunk they touch. Clipped halo is documented and not implemented. A chunk over about 1 MB gets `chunk_size_warnings` only. Runtime load callbacks are still not part of the file.
7. **Platforms.** Demo ships on Mac and Windows [S56]. Dev and the budget machine are the 8 GB M2 Air. Windows performance is not measured here (ADR-010). No platform-specific APIs outside `libs/dow_core/platform/`.
8. **Input and camera — Architect ruling, to land in the next `feature/architecture` docs commit (SHA to follow).** `IVehicleEntry` is the player contract. Method names match Gameplay at `25a594a` [S58]: `RequestEnter`, `RequestExit`, `HandOverInput`, `SuspendInput`, `ResumeInput`, `ReleaseInput`. `DrivingInput` (throttle, brake, steer, handbrake, horn, gear, seated look) is defined by Vehicles in `libs/dow_vehicle_api`. Gameplay uses that struct only by calling `IVehicleEntry`. Gameplay does not write it. After `HandOverInput` until `ReleaseInput`, Vehicles owns the driving controller and the vehicle camera hooks. The vehicle `Camera3D` is current. Gameplay's follow camera is inactive. Gameplay still reads `exit_vehicle` and `pause`. Vehicles does not write the parked body's transform. `DowVehicle` is the production node. `DowSandboxVehicle` is the M2 placeholder scene that instances it. Gameplay does not build either.
9. **Event bus / interfaces** to other systems: pedestrians, police/wanted, missions, audio, save/load, weather, damage VFX.
10. **Networking.** Milestone 2 is offline single-player (assumption). Determinism in `02` has to satisfy that assumption for Milestone 2. A later networked game is not decided here.
11. **Left-hand traffic — decided.** Bangladesh drives on the left. Directed edges and turns follow that. RHD vehicle layouts in the catalog (for example [S36]) match the rule.

## Entry contract (`IVehicleEntry`)

Copied from Gameplay's `docs/gameplay/interaction-and-vehicle-flow.md` on `feature/gameplay` at `78127f2` (PR #1). This section uses those names. It does not add methods and it does not use an engine type in a signature. `PlayerId` in that note is a stable id, not a raw pointer.

### `DowSandboxVehicle`

**Architect ruling, to land in the next `feature/architecture` docs commit (SHA to follow).** `DowVehicle` is the production Godot node. `DowSandboxVehicle` is the Milestone 2 placeholder scene. It instances `DowVehicle` with a placeholder mesh and driving controller. Both are owned by Vehicles under `game/modules/vehicle/`. Gameplay talks to `IVehicleEntry` only and never builds either scene. M2-7 depends on `DowSandboxVehicle` [S58]. The driving controller and the vehicle `Camera3D` start when `HandOverInput` returns and stop on `ReleaseInput`.

`IVehicleEntry` is the player-to-vehicle contract. `IVehicle` is the AI/traffic-to-vehicle contract (`set_control`, `state`, `set_lod`). `request_enter` and `exit` are removed from `IVehicle`. Vehicles implements both. The method list below is the player contract, checked against Gameplay at `778dbbe` [S58]. It is not an Unreal type.

### Methods this pack implements

| Method | Signature and meaning, as written in PR #1 |
|---|---|
| `RequestEnter` | `RequestEnter(playerId, seat) -> EnterGrant \| EnterDenied`. Milestone 2 call: `RequestEnter(playerId, Seat.Driver)`. Reserves the seat. Does not hand input over. `EnterGrant` is `{ seatId, seatWorldPose, enterAnimHint }` and carries no camera profile. Denied reasons in that note: `Occupied`, `Locked`, `TooFast`, `Destroyed`, `Unavailable`. |
| `RequestExit` | `RequestExit(playerId, seatId, preferredSide) -> ExitGrant \| ExitDenied`. `preferredSide` is `Left`, `Right`, or `Auto`. Call `SuspendInput` first. `ExitGrant` is `{ worldPose, yaw, exitAnimHint }`. Denied reasons: `NoValidPoint`, `Busy`, `Destroyed`. |
| `HandOverInput` | `HandOverInput(playerId, seatId)`. Seated commit. When it returns, Vehicle owns the driving controller, driving input, seated look, and the vehicle camera hooks. Vehicle may simulate driving only after this returns. Until it returns, Vehicle must not simulate driving input and must not enable vehicle camera hooks. |
| `SuspendInput` | `SuspendInput(playerId)`. Pause, cutscene, or exit in progress. Vehicle zeros driving control and holds the camera hooks. The seat and the handoff remain. |
| `ResumeInput` | `ResumeInput(playerId)`. Exit was denied, or pause or cutscene ended, and the player is still seated. Vehicle still owns the driving controller and the camera hooks. |
| `ReleaseInput` | `ReleaseInput(playerId)`. Exit committed, or `ForceExit`. Vehicle drops the driving controller and the camera hooks. Vehicle does not write the player. Gameplay then places the player at `ExitGrant.worldPose`. |

**Proposed by Gameplay, agreed by Vehicles** [S58]. `DrivingInput` is throttle, brake, steer, handbrake, horn, gear, and seated look. Vehicles defines it in `libs/dow_vehicle_api`. Gameplay calls `IVehicleEntry` only and does not write `DrivingInput`. The driving controller fills it after `HandOverInput`. Gameplay still reads `exit_vehicle` and `pause`. Those two are not part of `DrivingInput`. `VehicleControl`, used by AI through `set_control`, gains `bool horn` and still has no look.

Vehicles exposes a seat `Marker3D`. Whether it is named `seat_driver` or `Seat_Driver` is still open. On `HandOverInput`, Gameplay disables the player's `CharacterBody3D` (collision, physics, and processing off) and reparents the player's visual node under that marker. The body still exists. It is not replaced by `DowVehicle`. Vehicle does not write the parked body's transform. The visual moves because it is parented to the marker. On `ReleaseInput`, Gameplay reparents the visual back and places the player at the exit pose.

`RequestExit` returns `ExitGrant { worldPose, yaw, exitAnimHint }`. Vehicles chooses that pose: driver-side door first, clearance-checked (capsule fit, not inside geometry, not in a traffic volume Vehicles owns), then the other sides, then a rear point before denying. `ReleaseInput` does not write the player. Gameplay places the player at `ExitGrant.worldPose`.

Gameplay at `25a594a` also names `CanEnter(playerId, seat) -> bool`, `CancelEnter(playerId)`, `GetSeatWorldPose(seatId)`, `OnExitCommitted(playerId)`, and `ForceExit(playerId, fallbackPose?)` [S58]. `CancelEnter` is illegal after `HandOverInput` without an exit. `MaxEnterSpeed` is still unset; this note does not pick a number.

## B. Road graph `dow-road-graph/1.1`

Source: World Generation, `docs/architecture/road-graph-export-feasibility.md` section 9, commit `5a0d42d` (PR #8) [S57]. Section 9 is the contract this pack consumes. It is not an ADR. The Chief Architect may still override it. Where sections 1–8 of that note disagree with section 9, section 9 wins. `libs/dow_traffic_logic` is written against this JSON and its fixtures, engine-free.

### B1. Facts from schema 1.1
- **Version.** `schema: "dow-road-graph/1.1"` and `schema_version: "1.1"` are on the manifest and on every chunk. The verifier fails if they are missing or disagree.
- **Manifest.** `drivingSide: "left"`. Chunk size 256 m. Halo 48 m.
- **Ids.** Directed-edge id is a positive int64, packed from the OSM way id, segment position, and direction. Junction id is the OSM node id. The same edge id is used in every chunk the edge touches. v1.1 does not clip edge geometry.
- **Signals.** An approach signal attaches to the one downstream junction within 25 m, and only that junction: `control=signal`, `control_src="inferred_from_signal_node"`. Otherwise it stays an edge feature, a POI with `type=signal` (`edge`, `s_m`). The signal node itself stays `kind=through`, `control=uncontrolled`. This pack does not rename that POI to `kind=signal`; the schema uses `type`.
- **Restrictions.** Kept as data. If a restriction conflicts with oneway tags, `conflicts_with_oneway` is true, `resolved` is false, and the edges stay null. They are not inverted and not applied.
- **Alleys.** `is_alley` is set only from `service=alley` (`alley_src="osm_tag"`), a tagged OSM width ≤ 4.5 m (`alley_src="osm_width"`), or `overlays/alley_edges.json` (`alley_src="authored"`). Class-default widths never set the flag. The earlier `alley_src: heuristic` proposal is withdrawn. On the Mirpur 10 box this rule yields 0 alleys (World Gen-reported for that box). Where the flag is true, traffic still allows only CNG, cycle rickshaw, and motorcycle until real class data exists.
- **Clearance.** OSM `maxheight` becomes `clearance_m` plus `clearance_src` plus `clearance_verified`. Outside 3–8 m, `clearance_verified` is false: keep the number, do not use it for blocking. A sourced overlay obstacle with a numeric `clearance_m` overrides intersecting edges (`clearance_src="obstacle_overlay"`). The shipped overlay is empty. [S55] still has no pier size or spacing.
- **Widths.** `widthL` / `widthR` are usable carriageway width, constant along the edge, not a lane width and not a profile. Provenance is `widthL_src` / `widthR_src` (`osm_width`, `osm_lanes_x_class_lane_width`, or `class_default`). `width_override` is null or `{widthL, widthR, source, verified}`. The earlier "one constant per edge class only" wording is replaced by this per-edge rule.
- **Halo clip.** If a chunk file exceeds about 1 MB, the exporter records `chunk_size_warnings`. The clipped-halo follow-up (full geometry for the nearest 48 m; edges beyond the first junction past that as clipped geometry plus ids) is documented and **not implemented**. v1.1 still writes full unclipped halo geometry. No Mirpur 10 chunk reached 1 MB (World Gen-reported for that box).
- **POIs** snap as `(edge, s_m, side)`. Turn restrictions are in the file as data (see above). `give_way` and `traffic_calming` are POI or control values when the query contains them; on this box World Gen reports zero of each. They are not invented for other districts.
- **Mirpur 10 box only** (World Gen-reported, not `[SRC]`/`[EST]`, not city-wide): 146 vehicle ways; lanes tagged on 16%; maxspeed on 7.5%; width on 2.7%; surface tagged on 95%; 5 signals; 8 crossings; 5 bus stops; no median objects in OSM.

### B2. Consumer proposal awaiting World Gen
On the Mirpur 10 box, 3 of 5 signal nodes stay edge features because the only downstream junction within 25 m is a roundabout entry, and `control` stays `roundabout` [S57]. Section 9.12 left open whether the consumer would rather set `control=signal` on those entries.

**Proposal from this pack, not yet a reply from World Gen:** keep `control=roundabout` for those three. Treat the edge features as a stop line and a phased entry. Do not overwrite `roundabout` with `signal`.

### B3. Shape the libs read
Field names are the schema's. Values below are empty on purpose. Measured rows live in the world-gen export, which is gitignored.
```json
{
  "schema": "dow-road-graph/1.1",
  "schema_version": "1.1",
  "chunk": { "size_m": 256.0, "halo_m": 48.0 },
  "edges": [{
    "id": null,
    "widthL": null, "widthR": null,
    "widthL_src": null, "widthR_src": null,
    "width_override": null,
    "is_alley": false, "alley_src": null,
    "clearance_m": null, "clearance_src": null, "clearance_verified": null
  }],
  "nodes": [{ "id": null, "control": "uncontrolled", "control_src": null }],
  "pois": [{ "type": "signal", "edge": null, "s_m": null, "side": null }],
  "restrictions": [{ "conflicts_with_oneway": true, "resolved": false }]
}
```
The manifest repeats `schema`, `schema_version`, and `drivingSide: "left"`.

## Architect rulings

**Architect ruling, to land in the next `feature/architecture` docs commit (SHA to follow).** These replace the conflicts this pack had left standing against `57b2845`.

1. **Two contracts, both implemented by Vehicles.** `IVehicleEntry` is the player-to-vehicle contract: `RequestEnter`, `RequestExit`, `HandOverInput`, `SuspendInput`, `ResumeInput`, `ReleaseInput`, as in the Gameplay docs at `778dbbe` [S58]. `IVehicle` is the AI/traffic-to-vehicle contract: `set_control`, `state`, `set_lod`. `request_enter` and `exit` are removed from `IVehicle`. Seated look and driving input live in a player-only `DrivingInput` that Vehicles defines in `libs/dow_vehicle_api`. `VehicleControl` gains `bool horn` for AI honking, and still has no look.
2. **Nodes.** `DowVehicle` is the production Godot node. `DowSandboxVehicle` is the Milestone 2 placeholder scene. It instances `DowVehicle` with a placeholder mesh and driving controller. Both are owned by Vehicles under `game/modules/vehicle/`. Gameplay talks to `IVehicleEntry` only and never builds it.
3. **Seated exception for ARCHITECTURE.md §5.** Gameplay owns the InputMap, on-foot control and camera, interaction, UI, and entry/exit. After `HandOverInput` until `ReleaseInput`, Vehicles owns the driving controller and the vehicle camera hooks. The vehicle `Camera3D` is current and Gameplay's follow camera is inactive. Gameplay still reads `exit_vehicle` and `pause`.
4. **Road graph.** The contract is `dow-road-graph/1.1` (World Gen `5a0d42d`) [S57]. It replaces the Architect's v0 name `road_graph.v0.schema.json`. The Architect is writing `data/schemas/dow-road-graph.1.1.schema.json` from World Gen's section 9. This pack builds against 1.1.
5. **Tick rates (Proposed; S-0 verifies).** Engine physics 60 Hz. `max_physics_steps_per_frame` 4, set by Gameplay in `project.godot`. Engine-free AI/traffic decision logic is fixed at 20 Hz, with poses interpolated. All libs take `dt` explicitly. If 60 Hz vehicle physics blows the logic budget at S-0, near vehicles keep 60 Hz and the rest go kinematic at 20 Hz.
6. **`AGENT_RESPONSIBILITIES.md`.** This pack does not edit it. PR #2 already extends it. The path list resolves when PR #2 merges.

`VehicleLod` stays `Kinematic`, `Simplified`, `FullPhysics` for vehicles. ADR-006's four crowd tiers stay the pedestrian enum. That split was not one of these six rulings.

Clearance metres and pier dimensions for MRT-6 are Geo Researcher data. A request was sent. No values yet, so those fields stay empty.

The earlier rule that Vehicles writes the parked pawn's transform between `HandOverInput` and `ReleaseInput` is removed. The seated-body rule above replaces it.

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
- MRT Line-6 clearance metres and pier dimensions. [S55] does not give them. They are Geo Researcher data. A request was sent. No values yet, so `clearance_m` and pier size stay empty. Unverified clearance is not used for blocking [S57].
- Nothing was tested (no code, no engine). The performance and handling numbers are design targets/estimates, and my point-mass acceleration/top-speed figures come from a quick Python calculation of my own assumptions, not a simulation of the real vehicle.
