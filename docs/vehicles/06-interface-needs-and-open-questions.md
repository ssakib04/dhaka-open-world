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
- **MRT Line-6.** The elevated viaduct runs through this area [S55]. World Gen's proposal, pending the Architect, is hand-authored obstacle polygons with clearance values. [S55] and that reply give no clearance metres, so the sample leaves them empty.
- **Names and marks.** Real brand names are allowed. On-screen marks for now are the brand name plus a generic or stylized mark. Real manufacturer logos remain an open owner decision.
- **Dev machine and budget** [S56]. MacBook Air M2, 8 GB unified RAM, the only machine. Free tools only. Demo ships on Mac and Windows. Frame target: 30 fps at 1280×720 internal, upscaled. Traffic logic ≤ 1.0 ms for 60 simulated vehicles, ≤ 12 with a full mesh, ≤ 4 full physics (Godot physics; Jolt maturity in 4.7 **[unverified]**). Far vehicles are kinematic lane-following. Windows frame time is not measured on this machine (ADR-010).

## A. For the Chief Architect (id 2b4d0b4e-…)
Decisions still open:
1. **Engine.** Godot 4.7.x, pending S-0 [S56]. The seated hand-off stays the Gameplay method list below and does not switch to Unreal types. Godot terms are used only where the Architect defined them (`DowVehicle` node, `DowCoord`, GDExtension, `VehicleLod`). Physics backend for the four full-physics vehicles is Godot physics. Jolt in 4.7 is **[unverified]**. The fixed-timestep rate in hertz is not in ADR-010; it stays TBD.
2. **Code layout, after an engine ADR.** `docs/vehicles/` is already the notes path. Proposed later names, only once project files are allowed: `/Source/Vehicles/`, `/Source/Traffic/`, `/Content/Vehicles/`. Confirm those names with the Chief Architect. Do not add them in a docs change.
3. **Coordinate system**: units (assume metres), up axis, coordinate handedness, world origin and floating-origin/rebasing policy for large worlds; world size. Traffic side is already decided: left-hand. That is separate from the engine's axis convention.
4. **Simulation loop.** Fixed timestep, rate unnamed [S56, ADR-010]. The 60 Hz proposal is withdrawn. Frame budget is 33.3 ms (30 fps). Traffic logic ≤ 1.0 ms for 60 simulated vehicles (`04`). Whether traffic runs in jobs is still open. `set_control` is main-thread in the Architect's header.
5. **Data format** for definitions (proposal: JSON/YAML `VehicleDef`, hot-reloadable), asset pipeline format (glTF/FBX), naming convention.
6. **Streaming.** Schema 1.1 [S57]: 256 m chunks, 48 m halo, stable int64 ids, the same edge id on both sides of a boundary, full junction polygons in every chunk they touch. Clipped halo is documented and not implemented. A chunk over about 1 MB gets `chunk_size_warnings` only. Runtime load callbacks are still not part of the file.
7. **Platforms.** Demo ships on Mac and Windows [S56]. Dev and the budget machine are the 8 GB M2 Air. Windows performance is not measured here (ADR-010). No platform-specific APIs outside `libs/dow_core/platform/`.
8. **Input and camera — decided.** Names and signatures are Gameplay's, from PR #1 at `78127f2`: `RequestEnter`, `RequestExit`, `HandOverInput`, `SuspendInput`, `ResumeInput`, `ReleaseInput`. Seated look is handed-over input. The vehicle side writes the parked on-foot pawn's transform between `HandOverInput` and `ReleaseInput`. The Milestone 2 test actor is `DowSandboxVehicle`. The entry-contract section below is the copy this pack follows. The old proposal that Vehicles owns the driving controller from the start is withdrawn.
9. **Event bus / interfaces** to other systems: pedestrians, police/wanted, missions, audio, save/load, weather, damage VFX.
10. **Networking.** Milestone 2 is offline single-player (assumption). Determinism in `02` has to satisfy that assumption for Milestone 2. A later networked game is not decided here.
11. **Left-hand traffic — decided.** Bangladesh drives on the left. Directed edges and turns follow that. RHD vehicle layouts in the catalog (for example [S36]) match the rule.

## Entry contract (`IVehicleEntry`)

Copied from Gameplay's `docs/gameplay/interaction-and-vehicle-flow.md` on `feature/gameplay` at `78127f2` (PR #1). This section uses those names. It does not add methods and it does not use an engine type in a signature. `PlayerId` in that note is a stable id, not a raw pointer.

### `DowSandboxVehicle`

`DowSandboxVehicle` is the minimal drivable CNG-based test vehicle that implements `IInteractable` and `IVehicleEntry`. Gameplay's Milestone 2 task M2-7 depends on this actor. Gameplay does not build a stand-in driving controller or a stand-in vehicle camera for that test. The driving controller and the vehicle camera hooks on this actor start when `HandOverInput` returns and stop on `ReleaseInput`.

`DowSandboxVehicle` is the Milestone 2 test body that implements this hand-off. The Architect's Godot adapter name for the public surface is a `DowVehicle` node [S56]. Those two names are not merged in this pack; see Conflicts. The method list below stays the Gameplay contract. It is not rewritten as Unreal types, and it is not rewritten as the Architect's `IVehicle::request_enter` / `exit`.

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

## Conflicts (not resolved here)
- **Entry names.** Gameplay PR #1 uses `IVehicleEntry`: `RequestEnter`, `RequestExit`, `HandOverInput`, `SuspendInput`, `ResumeInput`, `ReleaseInput`, and seated look is handed over. The Architect's header [S56] uses `IVehicle::request_enter(DowId, Seat)`, `exit(DowId)`, and `set_control(VehicleControl)`. `VehicleControl` is throttle, brake, steer, handbrake, and gear. It has no horn and no look. This pack keeps the Gameplay hand-off. It does not silently rename it to the header.
- **Node name.** Milestone 2 test body: `DowSandboxVehicle`. Architect's Godot node: `DowVehicle`.
- **Who owns the seated camera.** ARCHITECTURE.md §5 lists camera and input under Gameplay, with no seated exception. The orchestrator hand-off gives vehicle camera hooks to Vehicles after `HandOverInput`. Both statements are left standing.
- **LOD enums.** `VehicleLod` is `Kinematic`, `Simplified`, `FullPhysics`. ADR-006's crowd tiers are Statistical, Lite, Animated, Full. Traffic vehicles use `VehicleLod` only.
- **ADR status.** ADR-0002 on `develop` says no engine. ADR-001 on the open architecture branch says Godot 4.7.x, Accepted-by-Owner pending S-0. The road-graph note's older section 8 still cites ADR-0002; section 9 is the graph contract.
- **Schema file.** INTEGRATION_GUIDELINES.md §3.1 names `road_graph.v0.schema.json`. The implemented contract is `dow-road-graph/1.1` in the feasibility note. No `data/schemas/` file for 1.1 was on commit `5a0d42d`. Libs should follow 1.1 until the Architect publishes the schema file.
- **Physics step.** ADR-010 requires a fixed timestep and does not name the rate. The 60 Hz figure is withdrawn, not replaced with a new guess.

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
