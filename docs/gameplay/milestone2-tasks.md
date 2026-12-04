# Milestone 2 Task Breakdown

Godot 4.7.x, ADR-001 Owner-approved pending spike S-0 (`feature/architecture` at `57b2845`). These notes do not add `game/`, `extensions/`, or `libs/` files. Implementation of those paths starts only after S-0 passes.

Gameplay owns the InputMap and character movement. The driving controller and the vehicle camera hooks stay with Vehicle and start at `HandOverInput`. The sandbox actor is `DowSandboxVehicle`. See `interaction-and-vehicle-flow.md`.

Sizing: **S** ≤ 0.5 day, **M** ≈ 1–2 days, **L** ≈ 3–4 days. Estimates assume S-0 has passed and the Architect’s `DowCoord` exists. They do not include the spike itself.

Budget for every playable step: MacBook Air M2, 8 GB unified RAM, the only machine; 30 fps at 1280×720 internal, upscaled, heat-soaked; game process ≤ 3 GB. Free tools only. Mac and Windows from the same project, no platform APIs outside `libs/dow_core/platform/`.

## Suggested order

```
M2-S0  Consume the S-0 spike outcome
  └─ M2-0  Godot project skeleton and save bridge
       └─ M2-1  Session autoload
            ├─ M2-2  InputMap and action state
            │    ├─ M2-3  CharacterBody3D movement
            │    │    └─ M2-4  AnimationTree
            │    └─ M2-5  SpringArm3D follow camera
            └─ M2-6  Interaction framework
                 └─ M2-7  Enter/exit with DowSandboxVehicle
                      └─ M2-8  Integration pass
M2-9  (parallel, after M2-1) Save section and stubs
```

M2-3 and M2-5 can proceed in parallel after M2-2. M2-6 can start after M2-1 and finish against a dummy `IInteractable` before `DowSandboxVehicle` exists. M2-7 depends on Vehicle adding that actor. Gameplay does not replace it.

## Tasks

### M2-S0 — Consume the S-0 spike outcome

- **Depends on:** ADR-001 spike S-0, owned by QA/Perf and the Architect, run on the Owner’s MacBook Air M2 (8 GB). Not owned by Gameplay.
- **Work:** Read the spike record. If all six criteria pass, write down the pinned Godot 4.7.x patch and Forward+ or Mobile. The on-foot body stays a `CharacterBody3D` on whatever 3D physics server that project uses. Jolt’s maturity is the vehicle spike’s question, not a second motor in this module. That note unblocks M2-0. If S-0 fails, leave M2-0 blocked. Do not choose another engine here.
- **Accept:** `docs/gameplay` states either the pinned patch and renderer, or that S-0 failed and M2-0 has not started. No `project.godot` is added by this task’s write-up.
- **Size:** S.

### M2-0 — Godot project skeleton and save bridge

- **Depends on:** M2-S0 pass. Do not start against an unpinned editor build.
- **Work:** Add `game/project.godot` (window 1280×720, autoload slots empty), `game/modules/gameplay/` GDScript glue, `game/config/`, `libs/dow_save` as engine-free C++20 (CMake, no `godot-cpp`), and `extensions/gameplay` only as the bridge into that lib. No driving controller and no vehicle camera. No platform APIs.
- **Accept:** Headless `godot --headless --check-only` passes on the pinned build. A dummy `CharacterBody3D` ticks in `_physics_process`. `libs/dow_save` unit-tests without the engine. Units in config are metres and radians.
- **Size:** M (L if the pinned build or the GDExtension ABI slips).

### M2-1 — Session autoload

- **Depends on:** M2-0.
- **Work:** Autoloads `GameState` and `GameSession`. States `Boot / MainMenu / Loading / InGame / Paused / Cutscene`. Sub-modes `OnFoot / InVehicle`. `state_changed` fires once per transition. `SceneTree.paused` stops the physics tick. While `InVehicle`, pause calls `SuspendInput` and unpause calls `ResumeInput`. Illegal transitions are rejected.
- **Accept:** A harness can run MainMenu → Loading → InGame → Paused → InGame. Pause stops the body and the follow camera. A seated pause suspends `DowSandboxVehicle` through `IVehicleEntry` without leaving the seat. Subscribers run once per transition.
- **Size:** S–M.

### M2-2 — InputMap and action state

- **Depends on:** M2-1.
- **Work:** Gameplay writes the InputMap in `game/project.godot`: `move_*`, `sprint`, `jump`, `look_*`, `interact`, `pause`, `exit_vehicle`, plus driving actions `throttle`, `brake`, `steer_*`, `handbrake`, `horn`. `PlayerActionState` gates are in the controller spec. The on-foot script does not read driving actions after `HandOverInput`.
- **Accept:** Pause swaps context (move does not leak). `Seated` does not move the `CharacterBody3D`. Look moves the `SpringArm3D` only while `OnFoot`. `exit_vehicle` and `pause` still reach Gameplay while seated. The same action names are used for the Mac and Windows exports.
- **Size:** S.

### M2-3 — CharacterBody3D movement

- **Depends on:** M2-2.
- **Work:** Walk / run, accel / decel, yaw rate, jump impulse and cut, coyote, jump buffer, slope limit, step height, air control. All of it in `_physics_process` via `move_and_slide`. Tunables from `game/config/player.json` (metres, radians).
- **Accept:**
  - Walk 1.6 m/s, run 5.5 m/s (±5%) on flat ground.
  - Jump works 0.12 s after walking off a ledge and when pressed 0.12 s before landing. No second jump in the air.
  - Walks a 45° slope and fails a 60° slope, given a 50° max (`floor_max_angle`).
  - A reversal decels then accels. Metres per simulation second match at a 30 fps render and at a higher render rate.
- **Size:** L.

### M2-4 — AnimationTree

- **Depends on:** M2-3.
- **Work:** Feed speed, floored, jump, and falling into an `AnimationTree`. No root motion unless a later note requires it. Placeholders are fine. Enter/exit clips play only during `Entering` / `Exiting`, before `HandOverInput` or after `ReleaseInput`.
- **Accept:** Idle, walk, and run blend. Jump starts on takeoff and land plays on grounding. The tree does not override `move_and_slide` translation.
- **Size:** M.

### M2-5 — SpringArm3D follow camera

- **Depends on:** M2-2. Can run in parallel with M2-3.
- **Work:** `SpringArm3D` and `Camera3D` only. Pitch clamps, exponential lag in `_process` on the interpolated body pose, collision margin, ease-out, ignore the player body. Tunables from the follow-camera rows. No vehicle camera in this task.
- **Accept:** While `OnFoot` the camera stays behind the body, shortens on occluders without clipping, and eases out. Look does not depend on render frame time. Pause freezes the arm. While `Seated` the arm is not current.
- **Size:** M.

### M2-6 — Interaction framework

- **Depends on:** M2-1. Better after M2-2 so `interact` exists. The dummy target is not a vehicle.
- **Work:** `IInteractable`, physics-space query and scoring, one focus, `focus_gained` / `focus_lost`, press and hold, Begin/End/Cancel, movement-lock flag. The query does not run while `Seated`.
- **Accept:** Only the highest-score valid target focuses. Leaving range cancels a hold. A test pickup can be taken once and then stops focusing. A second Begin while busy is ignored.
- **Size:** M.

### M2-7 — Enter/exit with DowSandboxVehicle

- **Depends on:** M2-3, M2-5, M2-6, and `DowSandboxVehicle` from the Vehicle engineer. That actor implements `IInteractable` and `IVehicleEntry`, including `RequestEnter`, `RequestExit`, `HandOverInput`, `SuspendInput`, `ResumeInput`, and `ReleaseInput`. It owns the driving controller and the vehicle camera hooks. Gameplay does not build that actor, that controller, or that camera.
- **Work:** Grounded enter, the handshake, transform ownership, deny paths, `ForceExit`, and the seated load path (skip the enter animation, call `HandOverInput`, do not snap the `SpringArm3D`).
- **Accept:**
  - A grounded `interact` seats the driver. After `HandOverInput`, driving input moves `DowSandboxVehicle`, not the parked body, and the follow arm is released.
  - Exit places the body at the point the sandbox actor validated. `ReleaseInput` returns input to the on-foot controller and snaps the `SpringArm3D`.
  - A denied enter leaves the player on foot with no handover. A denied exit leaves the player seated: driving control and vehicle camera hooks stay with Vehicle.
  - `ForceExit` returns on-foot control and the follow camera.
  - Cancelling mid-enter does not leave a reserved seat, a stuck `Entering` state, or a handover that was not released.
- **Size:** L.

### M2-8 — Integration, pause, and tuning

- **Depends on:** M2-4, M2-7.
- **Work:** Pause and resume in both sub-modes (`SuspendInput` / `ResumeInput` while seated). Snap the follow camera on on-foot teleport and on-foot load. Seated load uses the M2-7 handoff. Data-drive every on-foot parameter. A dev-only overlay (action state, sub-mode, whether input is handed over). Playtest the on-foot numbers on the M2 Air, heat-soaked, at 1280×720.
- **Accept:** One scene: spawn, run, jump, interact with a dummy, enter / be driven in / exit `DowSandboxVehicle`, pause and resume in both modes, no stuck state. The overlay is not in an export. The test does not require Gameplay to draw a vehicle camera. The game process for this scene stays within the 3 GB budget on the 8 GB machine.
- **Size:** M.

### M2-9 — Stubs and the save section (parallel after M2-1)

- **Depends on:** M2-1.
- **Work:** `IDowSaveParticipant` in `libs/dow_save`. Gameplay section is JSON: player pose in ENU float64 and an optional seated vehicle `DowId`. No `Node` pointers and no Godot `Resource` on disk. `CanSprint` and `CanDrive` default true. No slot UI.
- **Accept:** The lib round-trips a section without the engine. An empty payload does not crash the bridge. The on-foot controller and `CanEnter` can read the two flags.
- **Size:** S.

## Out of scope for M2

Combat, inventory UI, progression content, a save-slot UI, passenger seats, networking, crouch, slide, first person, aiming, swimming, and moving platforms beyond the body’s floor velocity.

Also out of scope here: the driving controller, vehicle physics, and the vehicle camera. Those are Vehicle’s after the player is seated.

## Open blockers

The Architect questions that still block work are in `architecture.md` §7. M2-0 additionally blocks on M2-S0. M2-7 blocks on `DowSandboxVehicle`.
