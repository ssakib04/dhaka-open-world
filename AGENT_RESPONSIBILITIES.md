# Agent Responsibilities

This document assigns every path in the repository to one role and names the branch that role works on. It exists so two agents do not edit the same files, and so review has a clear owner. Status describes the role, not a person. No role is staffed yet. `develop` is the integration branch and is not owned by a single role; see [`INTEGRATION_GUIDELINES.md`](INTEGRATION_GUIDELINES.md).

| Role | Owned paths | Branch | Status |
| --- | --- | --- | --- |
| Chief Architect | `README.md`, `ARCHITECTURE.md`, `PROJECT_ROADMAP.md`, `AGENT_RESPONSIBILITIES.md`, `DEVELOPMENT_BACKLOG.md`, `TECHNICAL_DECISIONS.md`, `ASSET_SOURCES_AND_LICENSES.md`, `INTEGRATION_GUIDELINES.md`, `CHANGELOG.md`, `CONTRIBUTING.md`, `docs/architecture/`, `data/schemas/**`, `libs/dow_core/**`, `CODEOWNERS` | `feature/architecture` | Not started |
| Geo Researcher | `docs/geo/`, `data/catalogue/`, `data/geo/**`, `tools/geo/**` | `feature/city-geography` | Not started |
| World Generation Engineer | `tools/worldgen/`, `libs/dow_roadgraph/**`, `libs/dow_tile/**`, `game/modules/world/**`, `extensions/world/**`, `data/tiles/**` (generated, git-ignored) | `feature/world-generation` | Not started |
| Environment Art Director | `docs/art/`, `game/assets/environment/**`, `game/assets/materials/**`, `tools/art/**` | `feature/environment` | Not started |
| Vehicle & Traffic Engineer | `docs/vehicles/`, `libs/dow_vehicle_api/**`, `libs/dow_traffic_logic/**`, `game/modules/{vehicle,traffic}/**`, `extensions/{vehicle,traffic}/**`, `game/assets/vehicles/**` | `feature/vehicles` | Not started |
| NPC & Behaviour Engineer | `docs/npc/`, `libs/dow_npc_logic/**`, `game/modules/npc/**`, `extensions/npc/**`, `game/assets/characters/**` | `feature/npc-ai` | Not started |
| Gameplay Engineer | `docs/gameplay/`, `game/project.godot`, `game/modules/gameplay/**`, `extensions/gameplay/**`, `libs/dow_save/**`, `game/config/**` | `feature/gameplay` | Not started |
| Story & Mission Designer | `docs/story/`, `libs/dow_mission/**`, `game/modules/mission/**`, `data/missions/**` | `feature/missions` | Not started |
| Audio & Immersion Designer | `docs/audio/`, `game/modules/audio/**`, `game/assets/audio/**` | `feature/audio` | Not started |
| QA & Performance Engineer | `docs/qa/`, `tests/`, `tools/qa/**`, `.github/workflows/**`, `config/perf/**` | `feature/optimization` | Not started |

A change to a path is authored on that role’s branch and reviewed by the path owner. Cross-cutting work still has one owning path: the author edits only paths they own, and asks the owner of any other path to take the rest.

## TODO

- [ ] Name the accountable person or agent for each role, and how to reach them.
- [ ] Set status values the team will actually use (for example Not started, Active, Blocked) and update this table when work begins.
- [ ] Confirm the path list still matches the tree after new directories are added. A new directory needs an owner in this table in the same change.
- [ ] Decide how `ASSET_SOURCES_AND_LICENSES.md` and `CHANGELOG.md` accept rows from other roles without two people editing them at once.
- [ ] Record deputies for review when the path owner is unavailable.
