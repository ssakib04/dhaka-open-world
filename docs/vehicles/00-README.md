# Dhaka Open World — Vehicles & Traffic docs (engine-agnostic draft v0.1)

Author: Vehicle & Traffic Engineer. Date: 2026-12-04 (Asia/Dhaka).
Status: **design drafts for review.** They are not architecture decision records. Accepted choices stay in [`TECHNICAL_DECISIONS.md`](../../TECHNICAL_DECISIONS.md), [`PROJECT_ROADMAP.md`](../../PROJECT_ROADMAP.md), and [`ARCHITECTURE.md`](../../ARCHITECTURE.md).

## Repo facts these notes follow
An earlier draft of this page described the repository as empty. That did not match the bootstrap, so the facts below replace it.

- **Engine.** [ADR-0002](../../TECHNICAL_DECISIONS.md) is Accepted: no game engine is selected, and notes under `docs/` stay engine-neutral. These drafts stay engine-agnostic for that reason. They do not treat Unity, Unreal, Chaos, Godot, or a language as the project choice.
- **Paths.** This directory is `docs/vehicles/`, owned by the Vehicle & Traffic Engineer, on branch `feature/vehicles` ([`AGENT_RESPONSIBILITIES.md`](../../AGENT_RESPONSIBILITIES.md)). There is no `Source/` or `Content/` tree. Engine project files stay out until a later ADR.
- **Opening area.** Mirpur 10, Mirpur 11, Pallabi, and Agargaon, played as one place ([ADR-0004](../../TECHNICAL_DECISIONS.md)). Expansion past those four places waits for Milestone 5.
- **Milestones.** Milestone 2 is real road geometry, a third-person player, and one drivable vehicle. Traffic is Milestone 3 ([`PROJECT_ROADMAP.md`](../../PROJECT_ROADMAP.md)). There is still no road-graph spec; `06` proposes one.
- **Names.** Real vehicle brand names are allowed. On-screen marks for now are the brand name plus a generic or stylized mark. Real manufacturer logos stay an open owner decision (`06` §C.5). [ADR-0003](../../TECHNICAL_DECISIONS.md) still forbids copying the reference game.
- **Orchestrator decisions (2026-12-03), recorded in `06`.** Gameplay owns on-foot control, interaction, and entry/exit (`IInteractable` / `IVehicleEntry`). After `HandOverInput`, Vehicles owns the driving controller and the vehicle camera hooks, including seated look. The Milestone 2 test actor is `DowSandboxVehicle`. Traffic is left-hand. The era is present-day Dhaka; the opening area has no BRT (`bus_brt` stays a deferred catalog entry). MRT Line-6's elevated viaduct runs through the opening area [S55]. The dev machine for budget proposals is a MacBook Air M2. The engine is still unselected. The Architect has proposed Godot 4 rather than Unreal for that machine, pending the owner's approval.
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
