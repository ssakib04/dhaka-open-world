# data/missions

Engine-free mission JSON for the Milestone 2 slice. Design notes: `docs/missions/04-milestone-2-slice.md`.

Commit `57b2845` on `feature/architecture` does not contain `data/schemas/` or a mission schema. These files follow the JSON Schema in `docs/missions/00-mission-framework.md` §9.1 (draft 2020-12). They also follow INTEGRATION_GUIDELINES §2: UTF-8, `schema_version` semver, `generator` `{tool, version, git_sha}`, 2-space indent, keys sorted at every level.

`generator.git_sha` is that architecture commit, the revision the fields were aligned to. It is not the hash of this file. `tool` is `hand-authored` until `libs/dow_mission` exists.

| File | Id | Ship |
|---|---|---|
| `m-004.json` | M-004 | Beginning. Stall, CNG, circle. |
| `m-018.json` | M-018 | Middle. Stand, then get away. |
| `m-019.json` | M-019 | End. Return the page. |
| `dialogue.json` | — | English and Bangla lines. Bangla is `[TV-LANG]`. Not a mission file. |
| `sa-002.json` | SA-002 | Post-launch side activity. |
| `sa-008.json` | SA-008 | Post-launch CNG fares. |

Filenames are lowercase. Archetype strings look like `vehicle.cng` and `npc.CH-003`, never a raw integer. The vehicle catalogue's class id `cng_auto` is a different string; someone has to map them.

Positions are location ids (`L-###`). ENU coordinates wait for the Geo Researcher's Mirpur 10 anchor (ADR-007). The runner is `game/modules/mission/core/mission_runner.gd` because ADR-002 reserves `libs/` for C++.
