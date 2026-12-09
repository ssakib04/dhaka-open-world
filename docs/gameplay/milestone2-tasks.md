# Milestone 2 Task Breakdown

Godot 4.7.x, ADR-001 Owner-approved pending spike S-0 (`feature/architecture` at `57b2845`). These notes do not add `game/`, `extensions/`, or `libs/` files. Implementation of those paths starts only after S-0 passes.

Gameplay owns the InputMap and on-foot movement. After `HandOverInput`, Vehicle owns the driving controller and the vehicle `Camera3D`. `DowVehicle` is the production node. `DowSandboxVehicle` is the Milestone 2 scene that instances it. Gameplay calls `IVehicleEntry` only. See `interaction-and-vehicle-flow.md`.

Physics in `project.godot`, set by Gameplay: 60 Hz and `max_physics_steps_per_frame` 4 (Proposed; S-0 verifies). Engine-free AI is a separate 20 Hz clock. S-0 pins the latest 4.7.x stable at spike time. The renderer is C2’s choice of Forward+ or Mobile; tasks use only features both support. Another agent’s project settings arrive as GitHub issues labelled `project-setting`. Gameplay applies them in its next PR (M2-PS).

Sizing: **S** ≤ 0.5 day, **M** ≈ 1–2 days, **L** ≈ 3–4 days. Estimates assume S-0 has passed and the Architect’s `DowCoord` exists. They do not include the spike itself.

Budget for every playable step: MacBook Air M2, 8 GB unified RAM, the only machine; 30 fps at 1280×720 internal, upscaled, heat-soaked; game process ≤ 3 GB. Free tools only. Mac and Windows from the same project, no platform APIs outside `libs/dow_core/platform/`.

## Suggested order

```
M2-S0  Consume the S-0 spike outcome
  └─ M2-0  Godot project skeleton and save bridge
       ├─ M2-PS  Apply project-setting issues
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

M2-3 and M2-5 can proceed in parallel after M2-2. M2-6 can start after M2-1 and finish against a dummy `IInteractable` before `DowSandboxVehicle` exists. M2-7 depends on Vehicle adding that scene, which instances `DowVehicle` and exposes a seat `Marker3D`. Gameplay does not build either node. The marker name `SeatDriver` is Proposed.

## Tasks

### M2-S0 — Consume the S-0 spike outcome

- **Depends on:** ADR-001 spike S-0, owned by QA/Perf and the Architect, run on the Owner’s MacBook Air M2 (8 GB). Not owned by Gameplay.
- **Work:** Read the spike record. The pin is the latest 4.7.x stable at spike time. The renderer is whichever of Forward+ or Mobile meets criterion C2. Record both. On-foot code keeps using `CharacterBody3D`, `SpringArm3D`, and `Camera3D`, which both renderers support. If S-0 fails, leave M2-0 blocked. Do not choose another engine here.
- **Accept:** `docs/gameplay` states the pinned patch and the C2 renderer, or that S-0 failed and M2-0 has not started. No `project.godot` is added by this task’s write-up.
- **Size:** S.

### M2-0 — Godot project skeleton and save bridge

- **Depends on:** M2-S0 pass. Do not start against an unpinned editor build.
- **Work:** Add `game/project.godot` (window 1280×720, physics tick 60 Hz, `max_physics_steps_per_frame` 4, autoload slots empty), `game/modules/gameplay/` GDScript glue, `game/config/`, `libs/dow_save` as engine-free C++20 (CMake, no `godot-cpp`), and `extensions/gameplay` only as the bridge into that lib. No driving controller and no vehicle camera. No platform APIs.
- **Accept:** Headless `godot --headless --check-only` passes on the pinned build. A dummy `CharacterBody3D` ticks in `_physics_process` at 60 Hz. `libs/dow_save` unit-tests without the engine. Units in config are metres and radians.
- **Size:** M (L if the pinned build or the GDExtension ABI slips).

### M2-PS — Apply `project-setting` issues

- **Depends on:** M2-0, so `game/project.godot` exists. Also depends on GitHub issues labelled `project-setting` from other agents.
- **Work:** Apply the requested keys in the next gameplay PR. Do not edit the requesting agent’s branch. Do not change the 60 Hz tick or `max_physics_steps_per_frame` 4 unless the Architect updates that Proposed setting. Skip any key that needs a platform API outside `libs/dow_core/platform/` or a paid tool.
- **Accept:** Each open `project-setting` issue is either applied in `project.godot` or answered on the issue with the reason it was not. The 60 Hz and step-cap settings are still present.
- **Size:** S.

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

- **Depends on:** M2-3, M2-5, M2-6, and `DowSandboxVehicle` from the Vehicle engineer. That scene instances `DowVehicle` and implements `IInteractable` and `IVehicleEntry`, including `RequestEnter`, `RequestExit`, `HandOverInput`, `SuspendInput`, `ResumeInput`, and `ReleaseInput`. It owns the driving controller and the vehicle `Camera3D`. It exposes a seat `Marker3D`. Gameplay does not build that scene, that controller, or that camera. Gameplay calls `IVehicleEntry` only.
- **Work:** Grounded enter, including the Proposed `MaxEnterSpeed` of 1.5 m/s read from Vehicle for the prompt. The handshake disables the `CharacterBody3D` and reparents the visual under the seat `Marker3D` (Proposed name `SeatDriver`). `RequestExit` returns `ExitGrant.worldPose` (driver-side door first, clearance-checked, then other sides). `ReleaseInput` only hands input back and does not write the player. Gameplay then reparents the visual and places the body at that pose. Also deny paths, `ForceExit`, and the seated load path (skip the enter animation, same park procedure, follow camera stays inactive). Vehicle never writes the player node (`docs/vehicles/06` at `1dbecbc`).
- **Accept:**
  - A grounded `interact` below `MaxEnterSpeed` seats the driver. After `HandOverInput`, driving input moves `DowVehicle`, not the parked body. The body’s collision, physics, and processing are off. The visual is under the seat `Marker3D`. The vehicle `Camera3D` is current and the follow camera is inactive.
  - `RequestExit` supplies the pose. `ReleaseInput` returns input and does not move the player. Gameplay reparents the visual, places the body at `ExitGrant.worldPose`, and snaps the `SpringArm3D`. The follow `Camera3D` is current.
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

Q4b in `architecture.md` §7 is still unanswered and does not block these tasks. The marker name `SeatDriver` and `MaxEnterSpeed` 1.5 m/s are Proposed and do not block M2-7. M2-0 blocks on M2-S0. M2-7 blocks on `DowSandboxVehicle`. M2-PS runs when a `project-setting` issue exists.
