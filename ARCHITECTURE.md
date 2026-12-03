# ARCHITECTURE.md — Dhaka Open World

Status: **DRAFT / Proposed** · Rev 2, 2026-12-04 (re-based on Owner's MacBook Air M2 + free-only) · Owner: Chief Architect
Decisions and evidence: `TECHNICAL_DECISIONS.md`. Contracts, budgets and process: `INTEGRATION_GUIDELINES.md`. Details: `docs/architecture/`.

## 1. Vision & scope
Original, geographically accurate open-world Dhaka (GTA-VI-class *quality reference*, nothing copied). First playable area: **Mirpur 10/11, Pallabi, Agargaon**. Pillars: authentic street-level density (traffic, rickshaws/CNGs/buses, crowds), streamed world, drivable vehicles, mission-driven story.
Owner decisions (2026-12-04): real Dhaka brands and landmarks allowed; OSM ODbL accepted; everything free (no paid LFS/tools/assets/engines); free Git LFS limits only; PRs into `develop`.
Reality check: the dev machine is a fanless MacBook Air M2 (ADR-001); "GTA-VI quality" is an art-direction reference, **not** a Milestone 2 target.
Owner answers (quoted): "My Mac has 8 GB RAM"; second PC: "No, only the Mac"; demo: "Demo on Mac and Windows"; engine: "Yes, Godot 4 approved pending the S-0 spike". Still open: macOS version and free disk (Q4b).

## 2. Assumptions (labelled)
- **A1** Dev HW: MacBook Air M2, **8 GB unified RAM (confirmed)**, only machine; macOS version/disk unknown. Fanless ⇒ judge performance **heat-soaked**. All budgets must fit 8 GB total system memory.
- **A2** CI: free GitHub runners only (Linux x64, macOS arm64 3 CPU/7 GB/14 GB disk). No GPU runners. Perf tests run locally.
- **A3** M2 scope (§6) and **30 fps at 1280×720 internal render, upscaled** (Proposed).
- **A4** Pre-revenue, free-only, Mac-first dev; **demo ships on Mac and Windows**; Windows is covered by CI builds + community testers (ADR-010), not local measurement.

## 3. Tech stack (ADR-001 Owner-approved pending S-0; others Proposed; ADR-001..010)
| Layer | Choice |
|---|---|
| Engine | **Godot 4.7.x** (exact patch pinned at S-0), native Metal driver on macOS, Forward+ or Mobile renderer (decide at S-0) |
| Languages | GDScript (glue/UI), **C++20** in `libs/` (engine-free) + **GDExtension** (godot-cpp) adapters for hot paths, Python 3.11 tooling |
| World | tile streaming module built on the WorldTile contract (256 m tiles), imposter/low-poly distant LOD, MultiMesh instancing |
| Rendering | modest: baked/simple lighting, MetalFX/upscaling from 1280×720, no GI-heavy features by default |
| Crowds/traffic | own data-oriented sim (`dow_npc_logic`, `dow_traffic_logic`) rendered via MultiMesh; 4 sim LODs (ADR-006) |
| Vehicles | Godot physics (Jolt option; maturity to verify at S-0) for near vehicles; kinematic lane-following for far |
| Navigation | Godot navigation (near), sidewalk/crossing graph from RoadGraph (far) |
| Data | JSON/GeoJSON + JSON Schema |
| VCS/CI | Git, **no-LFS default** (≤ 2 GiB LFS cap), GitHub Actions free tier |
| Audio | Godot audio (buses, spatial 3D) |
| Alternative | UE5 (lighter config) re-evaluated only if Owner has ≥16 GB RAM or a second capable PC — ADR-001 |

## 4. Repository layout and ownership
Lowercase paths aligned with the existing tree (`data/`, `tools/`, `tests/`, `docs/<role>/`). Single-owner paths ⇒ no merge conflicts. Cross-boundary edits go via PR to the owner; `data/schemas/**` and public interfaces in `libs/*/include/` also need Architect approval. **New top-level directories below need to be added to `AGENT_RESPONSIBILITIES.md` in the same change (Architect action).**

```
/ARCHITECTURE.md TECHNICAL_DECISIONS.md INTEGRATION_GUIDELINES.md ASSET_SOURCES_AND_LICENSES.md   (Architect)
/docs/architecture/**   /data/schemas/**   /libs/dow_core/**   /CODEOWNERS                       (Architect)
/data/catalogue/**  /data/geo/**  /tools/geo/**  /docs/geo/**                                      (Geo Researcher)
/libs/dow_roadgraph/**  /libs/dow_tile/**  /game/modules/world/**  /extensions/world/**
/tools/worldgen/**                                                                                (World Generation)
/libs/dow_traffic_logic/**  /libs/dow_vehicle_api/**  /game/modules/vehicle/**  /game/modules/traffic/**
/extensions/vehicle/**  /extensions/traffic/**  /game/assets/vehicles/**  /docs/vehicles/**       (Vehicle & Traffic)
/libs/dow_npc_logic/**  /game/modules/npc/**  /extensions/npc/**  /game/assets/characters/**
/docs/npc/**                                                                                      (NPC & Behaviour)
/game/project.godot  /game/modules/gameplay/**  /extensions/gameplay/**  /libs/dow_save/**
/game/config/**  /docs/gameplay/**                                                                (Gameplay)
/libs/dow_mission/**  /game/modules/mission/**  /data/missions/**  /docs/story/**                (Story & Mission)
/game/modules/audio/**  /game/assets/audio/**  /docs/audio/**                                     (Audio)
/game/assets/environment/**  /game/assets/materials/**  /tools/art/**  /docs/art/**              (Environment Art)
/tests/**  /tools/qa/**  /.github/workflows/**  /config/perf/**  /docs/qa/**                      (QA & Perf)
```
`game/` is the Godot project root (`game/project.godot`, owned by Gameplay; input map and character movement also Gameplay; vehicle physics is Vehicle & Traffic). GDExtension binaries are **built, not committed**. Full table: `docs/architecture/module-boundaries.md`.

## 5. Module overview (boundaries)
| Module | Responsibility | Exposes | Must NOT |
|---|---|---|---|
| Core | ids, CRS, math, event/log interfaces | `dow_core` | depend on anything |
| Geo data (pipeline) | curate OSM/GIS → clean GeoJSON with provenance | `data/geo`, `data/catalogue` | touch engine code |
| World Generation | road graph + tiles, tile import/streaming, scatter | RoadGraph, WorldTile, `IWorldQuery` | own vehicle/NPC behaviour |
| Vehicle | vehicle physics, control, damage, occupancy | `IVehicle`, `VehicleControl/State` | read tiles directly |
| Traffic | lane-graph traffic sim, signals, spawning | `ITrafficQuery` | place roads |
| NPC/Behaviour | pedestrians, crowds, schedules, perception | `INpc`, `ICrowdBudget` | drive vehicles directly |
| Gameplay | player, camera, input, interaction, UI, save/load, event bus | `ISaveParticipant`, events | contain world/AI logic |
| Story/Mission | mission graph, triggers, dialogue data | `IMissionHost` | spawn raw nodes (use spawn requests) |
| Audio | ambience, vehicle audio, music, mixer | `IAudioEvents` listener | gameplay decisions |
| Environment Art | building kits, materials, props, landmarks | asset registry | change code |
| QA/Perf | tests, budgets, CI, profiling | gates | edit others' modules |

## 6. Prototype-first plan (Milestone 2 — Proposed/assumption, scaled to M2 Air)
**M2 target (A3):** one **0.5 km × 0.5 km dense core around the Mirpur 10 circle** (inside a streamed ~1 km² area with low-detail outer tiles), generated from real data; player on foot + **one** drivable vehicle type; **≥ 60 animated + ≥ 400 statistical pedestrians** and **≥ 30 simulated vehicles (≤ 12 with full mesh)**; day/night (baked/simple); save/load; one 5-minute mission; **30 fps at 1280×720 internal (upscaled) on the M2 Air, heat-soaked**; T0–T2 CI green on free runners.

| Step | Output | Gate |
|---|---|---|
| P0 (no engine) | repo skeleton, schemas, `dow_core`, CI T0/T1, road graph + tile libs with unit tests, Geo Researcher delivers 0.25–1 km² dataset | schema validation + tests pass on free runners |
| **S-0 spike (≤2 wk)** | Godot spike on the Owner's M2 Air (criteria in ADR-001, incl. Windows CI export; S-0b UE dropped: 8 GB Mac) | ADR-001 fully Accepted (Owner pre-approved) or re-opened |
| P1 | Godot project, headless CI (T2), one generated tile with greybox buildings from footprints, player walks | T2 passes; perf baseline recorded locally |
| P2 | road meshes from graph, one drivable vehicle, lane-following traffic (greybox) | vehicle/traffic contract tests |
| P3 | statistical/lite pedestrians on sidewalks, crossings, signals | budgets in INTEGRATION_GUIDELINES §7 |
| P4 | art pass on landmark blocks, lighting, audio ambience | T3 local perf within budget |
| P5 | save/load + mission slice ⇒ **M2 done** | acceptance checklist `docs/architecture/m2-acceptance.md` (to write) |
Rule: every step ships something playable/measurable; build nothing the next step doesn't consume.

## 7. Dependency graph
Canonical copy with legend: `docs/architecture/dependency-graph.md`.
```mermaid
graph TD
  Core[dow_core]
  Geo[Geo Data + tools/geo]
  WG[World Generation]
  Veh[Vehicle]
  Trf[Traffic]
  NPC[NPC / Behaviour]
  GP[Gameplay + Save]
  Mis[Story / Mission]
  Aud[Audio]
  Art[Environment Art assets]
  QA[QA / Perf]
  Geo -->|GeoJSON + provenance| WG
  Core --> WG & Veh & Trf & NPC & GP & Mis & Aud
  WG -->|RoadGraph, WorldTile| Trf
  WG -->|sidewalk graph, nav data| NPC
  WG -->|content IDs| Art
  Art -->|asset packs| WG
  Trf -->|spawn/control via IVehicle| Veh
  NPC -->|enter/exit vehicle requests| Veh
  Veh --> GP
  NPC --> GP
  Mis -->|spawn requests, triggers| GP
  Mis -->|IWorldQuery| WG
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
- **Determinism:** world generation deterministic given (data hash, tool version, seed). Sim uses seeded RNG per system.
- **Streaming:** tile = unit of load/save/ownership (contract in INTEGRATION_GUIDELINES §3.2).
- **Events:** tag-addressed event bus in Gameplay (`Dow.<Module>.<Event>`); modules publish, Audio/Mission/QA subscribe.
- **Observability:** every module exposes stat counters (`dow_stat/<module>/*`) read by QA's perf capture.
- **Thermal awareness:** QA reports heat-soaked (≥ 15 min) frame times; design to 70 % of cold-run performance.

## 9. Risks (explicit)
| # | Risk | Likelihood/Impact | Mitigation |
|---|---|---|---|
| R1 | M2 Air (fanless; possibly 8 GB) can't hold dense Dhaka at 30 fps; throttles after minutes | High/High | scaled M2 scope; 720p internal + upscale; 4-tier sim LOD; heat-soaked benchmarks; budgets in §7 |
| R2 | GTA-VI-class fidelity is far beyond a small agent team on this hardware | High/High | quality reference ≠ M2 target; vertical slice first; stylised-realistic art direction |
| R3 | Godot lacks in-box open-world streaming/crowd/vehicle stack | High/Med | build on engine-free libs; small M2 area; S-0 spike proves streaming + instancing early |
| R4 | Godot's Metal driver labelled experimental; Jolt integration maturity unknown | Med/Med | S-0 tests Metal and MoltenVK/Compat fallbacks; pin version; report upstream |
| R5 | Free LFS (10 GiB storage + 10 GiB/month bandwidth; CI downloads count) exhausted | Med/High | ADR-004: no-LFS default, ≤ 2 GiB cap, CI skips LFS, assets outside git with manifests |
| R6 | OSM data gaps for Mirpur (ODbL accepted) | Med/High | Geo Researcher audit (§10); licensed/own surveys only |
| R7 | Dhaka traffic behaviour (mixed modes, weak lane discipline) breaks lane-graph traffic | High/Med | `mixed_zones` in RoadGraph; mixed-mode agents from P2 |
| R8 | CI limited: no GPU, macOS runners 7 GB/14 GB, concurrency 5, 500 MB artifacts | Med/Med | engine-free tests carry most coverage; T2 headless on Linux; perf tests local |
| R9 | Interface drift between agents | Med/High | versioned schemas, contract tests, Architect gate, CODEOWNERS |
| R10 | Real brands/landmarks (allowed) — trademark/likeness details | Low/Med | provenance + depiction notes (Geo G8); no copied logo imagery without licence note |
| R11 | Engine/version churn (Godot minor releases; godot-cpp ABI) | Med/Med | pin version; upgrade only via ADR |
| R12 | Free-only: no paid assets/tools/LFS | Med/High | ADR-009; own/procedural/free-licence assets with provenance |
| R13 | Mac has only 8 GB RAM (confirmed) and is the only perf-test machine; macOS version unknown | High/Med | Q4b (macOS/disk); S-0 records specs; keep editor ≤ 3 GB scenes; tolerate 8 GB |
| R14 | Key-person risk: all GPU truth comes from one laptop | Med/Med | scripted perf runs, committed JSON results; no second machine (Q5 = no) |
| R15 | Windows performance cannot be measured locally (no Windows machine) | Med/High | ADR-010: T5 Windows CI builds, portable-by-construction rules, budgets for weakest target, community tester JSONs, release gate |

## 10. Needs from the Geo Researcher
Full list: `docs/architecture/geo-researcher-requests.md` (unchanged in substance; M2 core area reduced to 0.5 km × 0.5 km inside a ~1 km² streamed area). Priority: (1) anchor lat/lon + bboxes (core 0.5 km × 0.5 km, streamed 1 km², full first-area polygon); (2) OSM audit with gap list; (3) provenance/licence manifest per dataset (ODbL attribution text); (4) building height/levels evidence; (5) road width/lane survey; (6) landmarks and brand list with depiction notes; (7) traffic/pedestrian behaviour references.
