# data/missions

Engine-free mission JSON for the Milestone 2 slice. Design notes: `docs/missions/04-milestone-2-slice.md`.

Commit `57b2845` on `feature/architecture` does not contain `data/schemas/` or a mission schema. These files follow the JSON Schema in `docs/missions/00-mission-framework.md` §9.1 (draft 2020-12). They also follow INTEGRATION_GUIDELINES §2: UTF-8, `schema_version` semver, `generator` `{tool, version, git_sha}`, 2-space indent, keys sorted at every level.

`generator.git_sha` is that architecture commit, the revision the fields were aligned to. It is not the hash of this file. `tool` is `hand-authored` until `libs/dow_mission` exists.

| File | Id | Milestone 2 |
|---|---|---|
| `M-004.json` | M-004 | 5-minute mission (compressed adda + one CNG loop) |
| `SA-002.json` | SA-002 | Adda Hours, after M-004 |
| `SA-008.json` | SA-008 | CNG fares inside the core, after M-004 |

No Godot scenes, scripts, or resources. `libs/dow_mission` and `game/modules/mission` are not in this directory. Positions are location ids (`L-###`). ENU coordinates wait for the Geo Researcher's Mirpur 10 anchor (ADR-007, deliverable G1).

The one vehicle class string is `cng` (proposed; Vehicle & Traffic has not confirmed it).
