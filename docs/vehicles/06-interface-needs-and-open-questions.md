# 06 — Interface needs & open questions

Requests and proposals. Where the repository has already accepted a choice, that choice is stated here and is not re-opened. There is still no road-graph spec. [ADR-0002](../../TECHNICAL_DECISIONS.md) accepts that no engine is selected.

Already accepted:

- **No engine** ([ADR-0002](../../TECHNICAL_DECISIONS.md)). Notes under `docs/` stay engine-neutral. `Source/` and `Content/` are not in the tree until a later ADR allows project files.
- **This directory** is `docs/vehicles/` on `feature/vehicles` ([`AGENT_RESPONSIBILITIES.md`](../../AGENT_RESPONSIBILITIES.md)).
- **Opening area** ([ADR-0004](../../TECHNICAL_DECISIONS.md)): Mirpur 10, Mirpur 11, Pallabi, and Agargaon. Old Dhaka, Gulshan, Banani, and Uttara wait for Milestone 5.
- **Milestones** ([`PROJECT_ROADMAP.md`](../../PROJECT_ROADMAP.md)): Milestone 2 is real roads, a third-person player, and one drivable vehicle. Traffic is Milestone 3. Police, missions, and save/load are Milestone 4.
- **Reference game** ([ADR-0003](../../TECHNICAL_DECISIONS.md)): Grand Theft Auto VI is a quality bar only. Its brands, map, and assets are not sources.

## A. For the Chief Architect (id 2b4d0b4e-…)
Decisions still open:
1. **Engine & version** (still open under ADR-0002). Candidates only: Unity / Unreal / Godot / custom, plus language(s) and physics backend. This fixes: wheel-collider vs custom raycast solver, ECS/jobs availability for traffic, determinism guarantees. No engine named outside an ADR is the project choice.
2. **Code layout, after an engine ADR.** `docs/vehicles/` is already the notes path. Proposed later names, only once project files are allowed: `/Source/Vehicles/`, `/Source/Traffic/`, `/Content/Vehicles/`. Confirm those names with the Chief Architect. Do not add them in a docs change.
3. **Coordinate system**: units (assume metres), up axis, handedness, world origin and floating-origin/rebasing policy for large worlds; world size.
4. **Simulation loop**: fixed physics step (proposal: 60 Hz), threading model, whether AI/traffic runs in jobs, frame budget for traffic (proposal: ≤ 2 ms) and vehicles.
5. **Data format** for definitions (proposal: JSON/YAML `VehicleDef`, hot-reloadable), asset pipeline format (glTF/FBX), naming convention.
6. **Streaming model**: chunk size, load/unload callbacks, stable IDs for edges/nodes across chunk boundaries.
7. **Target platform & performance targets** (PC/console/mobile; CPU/GPU budgets) — needed to finalise poly budgets in `05` and LOD radii in `04`.
8. **Input & camera ownership** (who owns player controller/camera: Vehicles or Gameplay?). Proposal: Vehicles owns driving controller; camera in Gameplay with vehicle-specific profiles from us.
9. **Event bus / interfaces** to other systems: pedestrians, police/wanted, missions, audio, save/load, weather, damage VFX.
10. **Networking**: single-player only? (affects determinism needs).
11. **Left-hand traffic** confirmation (my assumption; RHD vehicles).

## B. For World Generation (id 18b7bba1-…): road graph requirements
Please define (or accept this proposal as a starting point) a **road graph** exported per streaming chunk. All of the below is required for the traffic design in `04`.

### B1. Entities
**Edge** (directed or paired): `id` (stable, globally unique), `fromNode`, `toNode`, `centerline` (3D polyline, ≥ 1 point/5 m on curves; arc-length param), `widthProfile` (carriageway left/right bounds along `s`, in m, *real* usable width — not just nominal lane widths), `nominalLaneCount` (hint; markings may be absent), `oneWay`, `roadClass` (`motorway/elevated expressway/arterial/collector/local/alley/market/BRT/service`), `speedLimit` and `targetSpeed` (km/h), `surface` (`asphalt_good/broken/concrete/brick/dirt/waterlogged`), `roughness` (0–1), `slope`, `bankingOptional`, `curvature` (derived), `clearanceHeight` (bridges/underpasses/overhead wires — double-deckers need it; double-decker height ≈4.4 m is my estimate), `maxVehicleClass` (e.g., no trucks/legunas/rickshaws on expressways/BRT; policy sourced from rules TBD).
**Cross-section**: `footpath` width/side (BRT sample 1.5–3.0 m [S19]), `NMTlane` width (2.5–4.5 m [S19]), median (width, U-turn gaps), `parkingStripe` / `vendorEncroachment` zones (width reductions along `s`), drainage/waterlogging-prone flag.
**Node/Junction**: `id`, polygon, `controlType` (`none/police/signal/roundabout/stop`), connectors (`fromEdge`,`toEdge`, centerline through junction, allowed vehicle classes), conflict points between connectors (or World Gen supplies polygons and we compute), signal phase groups (if signalled), police post position, crossings, channelisation islands.
**Points of interest**: bus stops (curb position, `s`, capacity), rickshaw stands, CNG stands, taxi/leguna stands, parking lots, fuel/CNG stations, garages/depots (spawn/despawn), speed breakers, railway level crossings, ferries (if any).
**Spawn hints**: area-type tags (`commercial/market/residential/industrial/highway`) with demand multipliers; origin–destination zones.

### B2. Behavioural semantics we need World Gen to respect
- **Lane-less reality**: do *not* force lane markings; provide real usable widths. If markings exist, provide them as polylines for visuals only.
- Narrow alleys (3–6 m) as legitimate drivable edges for small vehicles (rickshaw/CNG/motorcycle) and non-drivable for buses/trucks — requires `maxVehicleClass`.
- Elevated expressway/flyover edges with correct Z (ramps), separate from ground edges, with explicit merge connectors.
- Connectivity guarantees: strongly connected main network; no dead-ends unless flagged; no zero-length edges; consistent orientation.
- Left-hand traffic orientation for directed edges and connector turns.

### B3. Runtime API wanted from World Gen
- `QueryNearestEdge(position) → (edgeId, s, lateralOffset)`.
- `SampleEdge(edgeId, s) → position, tangent, bounds, surface`.
- `GetEdgesInRadius(position, r)`.
- Chunk events: `OnEdgeChunkLoaded/Unloaded(chunkId, edgeIds)`; stable IDs on boundaries.
- Optional dynamic changes: road closures, construction, waterlogging.
- Export format: binary/JSON; version tag.

### B4. Proposed minimal graph JSON (strawman)
```jsonc
{ "version": 1,
  "edges": [ { "id": 101, "from": 5, "to": 8, "class": "arterial", "oneWay": false,
               "centerline": [[x,y,z], ...], "widthL": [[s,w], ...], "widthR": [[s,w], ...],
               "nominalLanes": 3, "speedLimitKph": 40, "surface": "asphalt_broken", "roughness": 0.4,
               "clearanceM": null, "maxVehicleClass": "any",
               "footpath": {"left": 2.0, "right": 1.5}, "nmtLane": {"left": 2.5} } ],
  "nodes": [ { "id": 5, "polygon": [[x,y],...], "control": "police", "connectors": [ {"from": 101, "to": 203, "path": [[x,y,z],...] } ] } ],
  "poi": [ { "type": "bus_stop", "edge": 101, "s": 123.4, "side": "left" } ] }
```

## C. For GTA-1 (orchestrator)
1. **Game era/setting**: present-day Dhaka (BRT corridor never got its buses; BRTC buses ran Dec 2024; project shelved Oct–Nov 2025 [S21,S22]) or an idealised/future Dhaka? Determines whether `bus_brt` (articulated 18 m, 140–160 pax [S19]) exists. I catalogued both options.
2. **Map scope for the prototype is decided:** Mirpur 10, Mirpur 11, Pallabi, and Agargaon ([ADR-0004](../../TECHNICAL_DECISIONS.md)). Vehicle mix, road widths, and junction types *inside those four places* still need Geo / World Gen research, and that research decides which TBD vehicles to measure next. Old Dhaka, Gulshan/Banani, and anything past this area wait for Milestone 5. Era is still open; see C1.
3. **Rating/content boundaries**: pedestrians/riders injuries, fire (CNG), crash gore, police interaction → affects damage and passenger-ejection mechanics.
4. **First drivable vehicle**: the roadmap requires one drivable vehicle in Milestone 2 and does not name it. This pack recommends the CNG auto-rickshaw, with Toyota Premio/Allion as a replacement fallback (`03`). Confirm or reject that recommendation.
5. **Licensing / asset sourcing**: who produces models (hand-made, purchased, AI-assisted)? Real brand names/logos (Bajaj, Toyota, Tata, Ashok Leyland) — allowed on screen, or generic look-alikes? ADR-0003 says the game's own brands are original and forbids copying the reference game. It does not say whether real manufacturer marks may appear. Names in `01` stay as research baselines either way.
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
- Nothing was tested (no code, no engine). The performance and handling numbers are design targets/estimates, and my point-mass acceleration/top-speed figures come from a quick Python calculation of my own assumptions, not a simulation of the real vehicle.
