# 05 — Ship scope, 31 Dec 2026

Three short missions, all inside the 0.5 km × 0.5 km Mirpur 10 core. One vehicle archetype: `vehicle.cng`. Scene budget while they run: at least 60 animated pedestrians and 30 simulated vehicles (the same cap as ARCHITECTURE.md §6: 60 animated, 400 statistical, 30 vehicles). About five minutes each. They are a complete tiny arc.

| File | Role |
|---|---|
| `data/missions/m-004.json` | Beginning. Stall, Rahela, get in the CNG, reach the circle. |
| `data/missions/m-018.json` | Middle. Talk to Gola at the stand, then get 30 m away before the timer. |
| `data/missions/m-019.json` | End. Bring the page back to Rahela and choose to tell the stall, or wait. |

Playable character is Nila (`CH-001`). Rahela (`CH-003`) and Gola (`CH-023`) are the only other speaking roles. Dialogue is a text box from `data/missions/dialogue.json` (English plus Bangla marked `[TV-LANG]`). No VO, no camera cutscene.

Systems used: on-foot movement, `vehicle.cng`, area / vehicle / timer / talk / escape triggers, checkpoint retry. Nothing else.

## Cut from each mission

- M-004 drops the pump-part handoff, the PKS bribe, and the second drive back to the stall. One drive, one timeout.
- M-018 is only the stand and the getaway. No rooftops, no second vehicle, no combat.
- M-019 is two talks and a choice. The radio broadcast, blackout, and rooftop mast are not in this build.

## Post-launch

M-001 through M-003, M-005 through M-010, M-011 through M-016, and side activities `sa-002` and `sa-008` (files kept, not in the ship arc). Load-shedding, flood, metro, rooftops, rickshaw, chase combat, wanted level, and recorded VO.

## Where the code lives

ADR-002 says `libs/` is C++20 with no engine headers. The playable runner is therefore GDScript with no `Node` in `game/modules/mission/core/mission_runner.gd`. `game/modules/mission/mission_host.gd` is the autoload: it polls `DowGameplay` at 20 Hz, calls `spawn_by_archetype`, and registers save section `&"missions"` on `DowSave`. Those Gameplay types are not in the tree yet. Tests use fakes under `game/modules/mission/tests/`.

`vehicle.cng` is the mission archetype string. The vehicle catalogue calls the same CNG `cng_auto`. Gameplay or Vehicle needs one mapping between those two strings. Do not spawn by a raw integer id.

`game/project.godot` is only enough to boot headless tests. Gameplay owns that file once their module lands.
