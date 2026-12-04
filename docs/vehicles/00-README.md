# Dhaka Open World — Vehicles & Traffic docs (draft v0.2, Godot 4.7.x pending S-0)

Author: Vehicle & Traffic Engineer. Date: 2026-12-04 (Asia/Dhaka).
Status: **design drafts for review.** They are not architecture decision records. Accepted choices stay in [`TECHNICAL_DECISIONS.md`](../../TECHNICAL_DECISIONS.md), [`PROJECT_ROADMAP.md`](../../PROJECT_ROADMAP.md), and [`ARCHITECTURE.md`](../../ARCHITECTURE.md).

## Repo facts these notes follow
An earlier draft of this page described the repository as empty. That did not match the bootstrap, so the facts below replace it.

- **Engine.** Planning follows the Chief Architect's ADR-001 on `feature/architecture` at `57b2845` (PR #2, still open) [S56]: **Godot 4.7.x** (exact patch pinned at spike S-0), Owner-approved pending S-0. Not Unreal Engine 5: no Chaos Vehicles, no Mass, no `IDowVehicle.h`. ADR-0002 on `develop` still says no engine is selected; that text has not been superseded in this branch. ADR-001 is Accepted-by-Owner pending S-0, and fully Accepted only if S-0 passes.
- **Paths.** On `feature/vehicles`, from the Architect's module table [S56]: `libs/dow_vehicle_api/`, `libs/dow_traffic_logic/`, `game/modules/vehicle/`, `game/modules/traffic/`, `extensions/vehicle/`, `extensions/traffic/`, `game/assets/vehicles/`, and `docs/vehicles/`. Engine-free logic is written in `libs/` first. No platform-specific APIs outside `libs/dow_core/platform/` (Architect-owned). This pack does not edit `AGENT_RESPONSIBILITIES.md`. PR #2 already extends it. Those paths resolve when PR #2 merges.
- **Opening area.** Mirpur 10, Mirpur 11, Pallabi, and Agargaon, played as one place ([ADR-0004](../../TECHNICAL_DECISIONS.md)). Expansion past those four places waits for Milestone 5.
- **Milestones.** Milestone 2 is real road geometry, a third-person player, and one drivable vehicle. Traffic is Milestone 3 ([`PROJECT_ROADMAP.md`](../../PROJECT_ROADMAP.md)). There is still no road-graph spec; `06` proposes one.
- **Names.** Real vehicle brand names are allowed. On-screen marks for now are the brand name plus a generic or stylized mark. Real manufacturer logos stay an open owner decision (`06` §C.5). [ADR-0003](../../TECHNICAL_DECISIONS.md) still forbids copying the reference game.
- **Architect rulings (recorded in `06`).** To land in the next `feature/architecture` docs commit (SHA to follow). `IVehicleEntry` is the player contract [S58]. `IVehicle` is the AI/traffic contract (`set_control`, `state`, `set_lod` only). `DrivingInput` in `libs/dow_vehicle_api` holds seated look and player driving input. `VehicleControl` gains `bool horn` and has no look. `DowVehicle` is the production node. `DowSandboxVehicle` instances it for Milestone 2. After `HandOverInput` until `ReleaseInput`, Vehicles owns the driving controller and the vehicle `Camera3D`. Gameplay still reads `exit_vehicle` and `pause`. Build against `dow-road-graph/1.1` [S57]. Engine physics 60 Hz and traffic decisions 20 Hz are Proposed; S-0 verifies. Traffic is left-hand. The era is present-day Dhaka; the opening area has no BRT (`bus_brt` stays a deferred catalog entry). MRT Line-6 runs through the area [S55]. Clearance metres and pier dimensions were requested from the Geo Researcher and are still empty. Dev machine: MacBook Air M2, 8 GB unified RAM, free tools only. Demo ships on Mac and Windows. Frame budget: 30 fps at 1280×720 internal [S56].
- No vehicle code is in this pack.

## Files
| File | Content |
|---|---|
| `01-vehicle-catalog.md` | Real-world data table + per-vehicle notes (CNG, cycle rickshaw, leguna, city bus, double-decker, articulated/BRT, Premio/Allion/Axio, motorcycle, trucks, pickups, ambulance) |
| `02-vehicle-architecture.md` | Physics model, per-class handling, damage model, data schema |
| `03-driving-mechanics-m2-cng.md` | Driving mechanics spec for the first drivable vehicle (Milestone 2): CNG auto-rickshaw, with justification |
| `04-traffic-ai-design.md` | Traffic AI: consumes lane graph, signal-less Dhaka intersections, lane-weaving, density LOD |
| `05-vehicle-asset-specs.md` | Dimensions, poly/texture budgets, rig requirements per vehicle |
| `06-interface-needs-and-open-questions.md` | What we need from Chief Architect / World Gen / GTA-1 |
| `07-sources.md` | Numbered source list; `[S#]` tags in the docs refer to it |

## Evidence labels used everywhere
- **[SRC]** figure taken from a cited source (manufacturer page preferred). `[S#]` gives the source.
- **[SRC-2]** only a secondary/aggregator site, or sources conflict; use with caution.
- **[EST]** my estimate or engineering derivation; the reasoning is stated. Not a measured fact.
- **[TUNE]** game-feel parameter chosen for gameplay, not a real-world claim.
- **TBD** not researched / not found. Nothing was made up to fill gaps.

## Known caveats
- Several vendor pages were only seen through search-result excerpts rather than a full page open (flagged in `07-sources.md`).
- Dhaka's actual fleet is old and heavily modified; manufacturer specs are *baselines*, not what is on the road.
- Trip-based modal shares (walking, rickshaw, …) are not the same as vehicle-count shares on the road. Use them only as rough spawn weights. The era is present-day Dhaka, and the opening area is Mirpur 10, Mirpur 11, Pallabi, and Agargaon.
