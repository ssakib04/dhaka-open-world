# Module boundaries & ownership (Proposed, rev 2)
Paths follow the existing repo case (`data/`, `tools/`, `tests/`, `docs/<role>/`) plus new `libs/`, `game/`, `extensions/`, `config/` (to be added to `AGENT_RESPONSIBILITIES.md`). Branch names are from that file.
Platform-specific code lives only in `libs/dow_core/platform/` (Architect-owned, already covered by `libs/dow_core/**`).
| Role (branch) | Owns (write) | May read/call | Public API (Architect-reviewed) |
|---|---|---|---|
| Chief Architect (`feature/architecture`) | root `*.md` docs, `docs/architecture/**`, `data/schemas/**`, `libs/dow_core/**`, `CODEOWNERS` | all | all contracts |
| Geo Researcher (`feature/city-geography`) | `data/catalogue/**`, `data/geo/**`, `tools/geo/**`, `docs/geo/**` | schemas | GeoJSON datasets + provenance manifest |
| World Generation (`feature/world-generation`) | `libs/dow_roadgraph/**`, `libs/dow_tile/**`, `game/modules/world/**`, `extensions/world/**`, `tools/worldgen/**`, `data/tiles/**` (generated, git-ignored) | data/geo, asset registry | RoadGraph, WorldTile, `IWorldQuery` |
| Vehicle & Traffic (`feature/vehicles`) | `libs/dow_vehicle_api/**`, `libs/dow_traffic_logic/**`, `game/modules/{vehicle,traffic}/**`, `extensions/{vehicle,traffic}/**`, `game/assets/vehicles/**`, `docs/vehicles/**` | RoadGraph, `IWorldQuery` | `IVehicle`, `IVehicleFactory`, `ITrafficQuery` |
| NPC & Behaviour (`feature/npc-ai`) | `libs/dow_npc_logic/**`, `game/modules/npc/**`, `extensions/npc/**`, `game/assets/characters/**`, `docs/npc/**` | world query, `IVehicle` | `INpc`, `ICrowdBudget` |
| Gameplay (`feature/gameplay`) | `game/project.godot`, `game/modules/gameplay/**`, `extensions/gameplay/**`, `libs/dow_save/**`, `game/config/**`, `docs/gameplay/**` (owns input map, character movement, event bus, save) | all public APIs | `ISaveParticipant`, event bus |
| Story & Mission (`feature/missions`) | `libs/dow_mission/**`, `game/modules/mission/**`, `data/missions/**`, `docs/story/**` | Gameplay/World/NPC/Vehicle public APIs | mission graph schema, `IMissionHost` |
| Audio (`feature/audio`) | `game/modules/audio/**`, `game/assets/audio/**`, `docs/audio/**` | event bus | `IAudioEvents` listener |
| Environment Art (`feature/environment`) | `game/assets/environment/**`, `game/assets/materials/**`, `tools/art/**`, `docs/art/**` | tile content IDs | `game/assets/environment/registry.json` |
| QA & Performance (`feature/optimization`) | `tests/**`, `tools/qa/**`, `.github/workflows/**`, `config/perf/**`, `docs/qa/**`; also owns the T5 Windows CI workflow and `tools/qa/perf_run` | everything (read) | budgets, test harness |

## Rules
1. One owner per path (CODEOWNERS). Cross-owner change = PR to owner; `data/schemas/**` and any public interface header also need Architect approval.
2. PRs go **into `develop`**; never push to `main`; merge after CI T0–T2 on free runners.
3. Breaking contract change = new `schema_version`/API version + ADR + migration note in INTEGRATION_GUIDELINES.
4. Binary assets only under `game/assets/**`, small and rare (ADR-004: no-LFS default, ≤ 2 GiB LFS cap); GDExtension binaries and generated tiles are never committed.
