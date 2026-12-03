# ARCHITECTURE.md — Dhaka Open World

Status: **DRAFT / Proposed** · 2026-12-04 · Owner: Chief Architect
Decisions and evidence: `TECHNICAL_DECISIONS.md`. Contracts and process: `INTEGRATION_GUIDELINES.md`. Details: `docs/architecture/`.

## 1. Vision & scope
Original, geographically accurate open-world Dhaka (GTA-VI-class *quality reference*, nothing copied). First playable area: **Mirpur 10/11, Pallabi, Agargaon**. Pillars: authentic street-level density (traffic, rickshaws/CNGs/buses, crowds), streamed world, drivable vehicles, mission-driven story.
Not yet documented (OPEN QUESTIONS): target platforms, min spec, target fps, art style budget, release plan, licensing of real-world names/brands.

## 2. Assumptions (labelled; none verified with the owner)
- A1 Dev HW: Windows 11, 6–8 cores, 16–32 GB RAM, mid-range 8 GB-VRAM GPU, NVMe.
- A2 CI: 1+ Windows runner (ideally GPU) + Linux runners.
- A3 Milestone 2 scope (§6). A4 Pre-revenue, PC-first.

## 3. Tech stack (Proposed; ADR-001..008)
| Layer | Choice |
|---|---|
| Engine | Unreal Engine 5.x (version pinned at spike S-0), C++20 |
| World | World Partition + One-File-Per-Actor + HLOD, PCG, Large World Coordinates |
| Rendering | Nanite + Lumen + VSM with a scalability fallback (no Lumen) for mid-range |
| Crowds/traffic | MassEntity/MassGameplay + custom lane-graph traffic logic (engine-free lib) |
| Vehicles | Chaos Vehicles for near/player vehicles; kinematic lane-following for far |
| Navigation | UE NavMesh (pedestrians near), sidewalk/crossing graph (pedestrians far) |
| Tooling | Python 3.11 (GIS pipeline, editor scripting, QA), CMake for engine-free libs |
| Data | JSON/GeoJSON + JSON Schema; FlatBuffers/binary optional for tiles later |
| VCS/CI | Git + LFS for binary assets; GitHub Actions; UAT/commandlets headless |
| Audio | UE MetaSounds/audio engine (Wwise only by later ADR) |

## 4. Repository layout and ownership
Single-owner paths → no binary merge conflicts. Cross-boundary edits go via PR to the owner + Architect review for `Data/schemas/` and `*/Public/` headers.

```
/ARCHITECTURE.md  TECHNICAL_DECISIONS.md  INTEGRATION_GUIDELINES.md   (Architect)
/docs/architecture/**                                                  (Architect)
/Data/schemas/**                    contracts (JSON Schema)           (Architect; WorldGen proposes)
/Data/geo/**                        raw/curated GIS inputs            (Geo Researcher)
/Data/missions/**                   mission graphs (JSON)             (Story/Mission)
/Libs/dow_core/**                   ids, math, CRS, logging iface     (Architect)
/Libs/dow_roadgraph, dow_tile/**    graph + tile libs                 (World Generation)
/Libs/dow_traffic_logic/**          lane-following, signals, IDM      (Vehicle/Traffic)
/Libs/dow_npc_logic/**              needs/schedules/utility AI        (NPC/Behaviour)
/Libs/dow_save/**  /Source/DowGame/**   save schema+migration; game module (Gameplay)
/Libs/dow_mission/**                mission graph runtime             (Story/Mission)
/Plugins/DowWorld/**                tile import, streaming, PCG       (World Generation)
/Plugins/DowVehicle/**  DowTraffic/**                                 (Vehicle/Traffic)
/Plugins/DowNPC/**                                                    (NPC/Behaviour)
/Plugins/DowGameplay/**             player, input, camera, interaction, UI (Gameplay)
/Plugins/DowMission/**                                                (Story/Mission)
/Plugins/DowAudio/**  /Content/Dow/Audio/**                           (Audio)
/Content/Dow/Environment/**  /Content/Dow/Materials/**  /Tools/art/** (Environment Art)
/Content/Dow/Vehicles/**                                              (Vehicle/Traffic)
/Content/Dow/Characters/**                                            (NPC/Behaviour)
/Tools/geo/**                                                          (Geo Researcher)
/Tools/worldgen/**                                                     (World Generation)
/Tests/**  /Tools/qa/**  /.github/workflows/**  /Config/perf/**       (QA/Perf)
```
Full table with allowed dependencies: `docs/architecture/module-boundaries.md`.

## 5. Module overview (boundaries)
| Module | Responsibility | Exposes | Must NOT |
|---|---|---|---|
| Core | ids, CRS, math, event/log interfaces | `dow_core` | depend on anything |
| Geo data (pipeline) | curate OSM/GIS → clean GeoJSON w/ provenance | `Data/geo` | touch engine code |
| World Generation | road graph + tiles, UE import, streaming, PCG scatter | RoadGraph, WorldTile contracts, `IDowWorldQuery` | own vehicle/NPC behaviour |
| Vehicle | vehicle physics, control, damage, occupancy | `IDowVehicle`, `FDowVehicleControl/State` | read tiles directly |
| Traffic | lane-graph traffic sim, signals, spawning | `IDowTrafficQuery` | place roads |
| NPC/Behaviour | pedestrians, crowds, schedules, perception | `IDowNpc`, crowd budgets | drive vehicles directly (use Vehicle API) |
| Gameplay | player, camera, input, interaction, combat (later), UI, save/load | `IDowSaveParticipant`, game events | contain world/AI logic |
| Story/Mission | mission graph, triggers, dialogue data | `IDowMissionHost` | spawn raw actors (use spawn requests) |
| Audio | ambience, vehicle audio, music, mixer | `IDowAudioEvents` listener | gameplay decisions |
| Environment Art | building kits, materials, props, landmarks | content packs registered by ID | change code |
| QA/Perf | tests, budgets, CI, profiling | gates | edit others' modules (files issues/PRs) |

## 6. Prototype-first plan (Milestone 2 = Proposed/assumption)
**M2 target (A3):** one 1 km × 1 km vertical slice around Mirpur 10 circle, generated from real data; player on foot + one drivable vehicle; ≥ 150 pedestrians and ≥ 40 traffic vehicles visible via Mass tiers; day/night; save/load; one 5-minute mission; 30 fps @1080p on A1 hardware; headless CI green.

| Step | Output | Gate |
|---|---|---|
| P0 (no engine) | repo skeleton, schemas, `dow_core`, CI T0/T1, road graph + tile libs with unit tests, Geo Researcher delivers 1 km² dataset | schema validation + tests pass |
| S-0 spike (≤2 wk) | engine hardware/headless spike (ADR-001 gate) | ADR-001 → Accepted or re-opened |
| P1 | empty UE project, cook in CI, world loads one generated tile with greybox buildings from footprints, player walks | T2 passes; perf baseline recorded |
| P2 | road meshes from graph, one drivable vehicle, lane-following traffic (graybox) | vehicle/traffic contract tests |
| P3 | pedestrians via Mass + sidewalks, crossings, signals | budgets in INTEGRATION_GUIDELINES §7 |
| P4 | art pass on landmark blocks, lighting, audio ambience | perf T3 within budget |
| P5 | save/load + mission slice → **M2 done** | acceptance checklist in `docs/architecture/m2-acceptance.md` (to write) |
Rule: every step ships something playable/measurable; no system is built that the next step doesn't consume.

## 7. Dependency graph
Canonical copy with legend: `docs/architecture/dependency-graph.md`.
```mermaid
graph TD
  Core[dow_core / DowCore]
  Geo[Geo Data + Tools/geo]
  WG[World Generation]
  Veh[Vehicle]
  Trf[Traffic]
  NPC[NPC / Behaviour]
  GP[Gameplay + Save]
  Mis[Story / Mission]
  Aud[Audio]
  Art[Environment Art content]
  QA[QA / Perf]
  Geo -->|GeoJSON + provenance| WG
  Core --> WG & Veh & Trf & NPC & GP & Mis & Aud
  WG -->|RoadGraph, WorldTile| Trf
  WG -->|sidewalk graph, navmesh data| NPC
  WG -->|content IDs| Art
  Art -->|asset packs| WG
  Trf -->|spawn/control via IDowVehicle| Veh
  NPC -->|enter/exit vehicle requests| Veh
  Veh --> GP
  NPC --> GP
  Mis -->|spawn requests, triggers| GP
  Mis -->|IDowWorldQuery| WG
  Aud -.->|listens: game events| GP
  Aud -.-> Veh
  Aud -.-> NPC
  GP --> Save[(Save data)]
  Veh --> Save
  NPC --> Save
  Mis --> Save
  QA -.->|tests + budgets| WG & Veh & Trf & NPC & GP & Mis & Aud
```
Rules: arrows = "depends on"; no cycles; Audio and QA are observers only; dotted = event/listener coupling only.

## 8. Cross-cutting
- **Determinism:** world generation is deterministic given (data hash, tool version, seed). Sim uses seeded RNG per system for replay/QA.
- **Streaming:** tile = unit of load/save/ownership (ADR-003; contract in INTEGRATION_GUIDELINES §3).
- **Events:** gameplay-tag-addressed event bus in Gameplay; modules publish, Audio/Mission/QA subscribe.
- **Observability:** every module registers stat counters (`DowStat.<Module>.*`) read by QA perf capture.

## 9. Risks (explicit)
| # | Risk | Likelihood/Impact | Mitigation |
|---|---|---|---|
| R1 | Mid-range GPU can't hold Nanite+Lumen+VSM at Dhaka density | High/High | spike S-0; scalability fallback; aggressive HLOD/instancing; budgets in CI T3 |
| R2 | GTA-VI-class fidelity is far beyond a small agent team + mid-range HW | High/High | define "quality reference" as art-direction target, not M2 scope; vertical slice first |
| R3 | AI agents can't operate editor GUI; binary .uasset edits unreviewable | High/High | ADR-005 script-everything; Blueprint-free logic; generated content |
| R4 | Git/LFS bloat and merge conflicts on binaries | Med/High | ADR-004; Owner decision: FREE LFS limits only, small footprint; single-owner paths; generated artifacts not committed |
| R5 | OSM data gaps/errors for Mirpur; ODbL obligations | Med/High | Geo Researcher audit (§10); field-survey substitutes (imagery licences!); legal Q |
| R6 | Dhaka traffic behaviour (non-lane-disciplined, mixed modes, pedestrians crossing) breaks conventional lane-graph traffic | High/Med | traffic model supports "lane-free" zones and mixed-mode agents from P2; research spike |
| R7 | CI cost/time: Windows+GPU runners, UE build | Med/Med | tiered CI; engine-free libs on Linux; cache DDC/Intermediate |
| R8 | Interface drift between agents | Med/High | versioned schemas, contract tests, Architect gate, CODEOWNERS |
| R9 | Real-world brands/people/landmarks IP and cultural sensitivity | Med/Med | Owner decision 2026-12-04: real Dhaka brands and landmarks allowed; keep cultural sensitivity review in Environment Art |
| R10 | Engine/version churn (UE minor upgrades break plugins) | Med/Med | pin version; upgrade only via ADR |
| R11 | UE source-build/compile needs (12–16 cores recommended) exceed A1 | Med/Med | use launcher binary build; avoid engine-source changes |
| R12 | Free-only constraint (Owner): no paid LFS, tools, assets or engines | Med/High | ADR-009; free engine/tools only, no paid marketplace assets, binaries kept out of git when free LFS is insufficient |

## 10. Needs from the Geo Researcher
Full list with formats: `docs/architecture/geo-researcher-requests.md`. Priority: (1) anchor lat/lon + bbox for M2 1 km² (Mirpur 10 circle) and the full first-area polygon; (2) OSM audit (roads, lanes, one-way, signals, crossings, footpaths, buildings, heights, landuse) with gap list; (3) licence/provenance statement per dataset (ODbL etc.); (4) building height/levels evidence; (5) road width/lane-count survey data; (6) landmarks list with permissible-use notes; (7) traffic/pedestrian behaviour references (mode share, density, peak hours).
