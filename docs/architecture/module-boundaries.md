# Module boundaries & ownership (Proposed)
| Agent | Owns (write) | May read/call | Public API (Architect-reviewed) |
|---|---|---|---|
| Chief Architect | `/*.md` top-level docs, `/docs/architecture/**`, `/Data/schemas/**`, `/Libs/dow_core/**`, `CODEOWNERS` | all | all contracts |
| Geo Researcher | `/Data/geo/**`, `/Tools/geo/**`, `/docs/geo/**` | schemas | GeoJSON datasets + provenance manifest |
| World Generation | `/Libs/dow_roadgraph/**`, `/Libs/dow_tile/**`, `/Plugins/DowWorld/**`, `/Tools/worldgen/**`, `/Data/tiles/**` (generated, git-ignored) | Data/geo, Art registry | RoadGraph, WorldTile, `IDowWorldQuery` |
| Vehicle/Traffic | `/Libs/dow_traffic_logic/**`, `/Plugins/DowVehicle/**`, `/Plugins/DowTraffic/**`, `/Content/Dow/Vehicles/**` | RoadGraph, `IDowWorldQuery` | `IDowVehicle`, `IDowTrafficQuery` |
| NPC/Behaviour | `/Libs/dow_npc_logic/**`, `/Plugins/DowNPC/**`, `/Content/Dow/Characters/**` | world query, `IDowVehicle` | `IDowNpc`, `IDowCrowdBudget` |
| Gameplay | `/Plugins/DowGameplay/**`, `/Source/DowGame/**`, `/Libs/dow_save/**`, `/Config/**` (except perf) | all public APIs | `IDowSaveParticipant`, game events |
| Story/Mission | `/Libs/dow_mission/**`, `/Plugins/DowMission/**`, `/Data/missions/**`, `/docs/story/**` | Gameplay/World/NPC/Vehicle public APIs | mission graph schema, `IDowMissionHost` |
| Audio | `/Plugins/DowAudio/**`, `/Content/Dow/Audio/**` | event bus | `IDowAudioEvents` listener |
| Environment Art | `/Content/Dow/Environment/**`, `/Content/Dow/Materials/**`, `/Tools/art/**` | tile content IDs | asset-pack manifest `Content/Dow/Environment/registry.json` |
| QA/Perf | `/Tests/**`, `/Tools/qa/**`, `/.github/workflows/**`, `/Config/perf/**` | everything (read) | budgets, test harness |

## Rules
1. One owner per path (enforced via CODEOWNERS). Cross-owner change = PR to owner; `Data/schemas/**` and any `Public/` header change also needs Architect approval.
2. Branch naming: `feature/<area>` (long-lived, owner) and `feature/<area>/<topic>` (short-lived). Never push to `main`; merge via PR after CI T0–T2.
3. Breaking contract change = new `schema_version`/API version + ADR + migration note in INTEGRATION_GUIDELINES.
4. Binary assets only under `/Content/**`, LFS-tracked, by Environment Art, Vehicle, NPC, Audio owners respectively.
