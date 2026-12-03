# Milestone 2 Task Breakdown

Implementation waits until the Chief Architect selects an engine and publishes motor, input, and animation interfaces. [ADR-0002](../../TECHNICAL_DECISIONS.md) still says no engine is selected. These notes stay engine-neutral and do not add `Source/` or project files.

The seated-control ruling is already reflected below. Gameplay builds on-foot control, interaction, and entry/exit. The driving controller and the vehicle camera hooks are the Vehicle engineer’s, and they start when `HandOverInput` is called. See `interaction-and-vehicle-flow.md`.

Sizing: **S** ≤ 0.5 day, **M** ≈ 1–2 days, **L** ≈ 3–4 days. Estimates assume the Architect interfaces already exist; they do not include engine bootstrap.

## Suggested order

```
M2-0  Engine adapters (blocked on an engine ADR)
  └─ M2-1  Game state machine
       ├─ M2-2  On-foot input contexts + action state
       │    ├─ M2-3  Character movement (walk/run/jump, slopes)
       │    │    └─ M2-4  Animation hook-up (locomotion / jump)
       │    └─ M2-5  Follow camera + collision
       └─ M2-6  Interaction framework
            └─ M2-7  Vehicle enter/exit handover
                 └─ M2-8  Integration pass (pause, load snap, tuning data)
M2-9  (parallel, after M2-1) Reserved stubs: inventory, progression, save payload
```

M2-3 and M2-5 can proceed in parallel after M2-2. M2-6 can start after M2-1 and finish prompts against a dummy interactable before vehicles exist. M2-7 uses the sandbox vehicle actor the Vehicle engineer will add. That actor implements `IVehicleEntry` and brings the driving controller and the vehicle camera hooks (Vehicle engineer `2f5008e1-7ae0-47ae-aa89-ba4393fdf5c2`). Gameplay does not replace that actor with one of its own.

## Tasks

### M2-0 — Bind Architect interfaces

- **Depends on:** An engine ADR, plus `IInput`, `ICharacterMotor`, `IAnimation`, `IPhysicsQuery`, `ITime` (and a data-asset convention). Do not start this task by picking an engine in the gameplay module.
- **Work:** Create `Source/Player/` and `Source/Gameplay/` skeletons, adapters only, no gameplay policy. No driving controller and no vehicle camera in these skeletons.
- **Accept:** Project compiles; a dummy on-foot pawn can be spawned and ticked through the adapters. Units documented (m vs cm).
- **Size:** M (may become L if interfaces arrive late or change).

### M2-1 — Game state machine and session

- **Depends on:** M2-0.
- **Work:** `GameStateMachine`, `GameSession`, states `Boot / MainMenu / Loading / InGame / Paused / Cutscene`, sub-modes `OnFoot / InVehicle`. Pause freezes `ITime`. While `InVehicle`, pause also calls `SuspendInput` and unpause calls `ResumeInput`. Illegal transitions rejected.
- **Accept:** Can drive MainMenu → Loading → InGame → Paused → InGame in a test harness; pause stops the on-foot motor and the follow camera; a seated pause suspends Vehicle through `IVehicleEntry` without leaving the seat; subscribers fire once per transition.
- **Size:** S–M.

### M2-2 — On-foot input contexts and action state

- **Depends on:** M2-1, Architect action map.
- **Work:** Bind `Move`, `Sprint`, `Jump`, `Look`, `Interact`, `Pause`, `ExitVehicle` for the on-foot and session contexts. Contexts: OnFoot, Paused, UI. `PlayerActionState` gates (see controller spec). Do not bind a Gameplay driving context that reads throttle or steer after `HandOverInput`.
- **Accept:** Pausing swaps context (move does not leak). `Seated` does not move the on-foot motor. Look reaches the follow camera only while `OnFoot`. `ExitVehicle` and `Pause` still reach Gameplay while seated.
- **Size:** S.

### M2-3 — Third-person movement

- **Depends on:** M2-2.
- **Work:** Walk / run, accel / decel, rotation rate, jump impulse + cut, coyote time, jump buffer, slope walk / wall, step-up via motor, air control. All tunables data-driven from the on-foot rows of the controller-spec table.
- **Accept:**
  - Walk 1.6 m/s, run 5.5 m/s (±5%) on flat ground in meter units (or scaled).
  - Jump works 0.12 s after walking off a ledge and when pressed 0.12 s before landing; no double jump.
  - Walks a 45° slope, fails a 60° slope (given 50° max).
  - 180° reverse uses decel then accel; stable at 30 fps and 60 fps.
- **Size:** L.

### M2-4 — Animation integration

- **Depends on:** M2-3, Architect `IAnimation`.
- **Work:** Feed speed / grounded / jump / falling to the loco graph. No root-motion unless Architect mandates it. Placeholders OK if art is late. Enter/exit clips, if any, play only during `Entering` / `Exiting`, before `HandOverInput` or after `ReleaseInput`.
- **Accept:** Idle ↔ walk ↔ run blend without sliding feet worse than the placeholder anims; jump start on takeoff; land on grounding. Does not override motor translation unless root motion is approved.
- **Size:** M.

### M2-5 — Follow camera and collision

- **Depends on:** M2-2 (needs on-foot look input and a pawn pivot). Can parallel M2-3.
- **Work:** Follow rig only, pitch clamps, time-constant lag, sphere-sweep collision, ease-out, ignore the possessed on-foot pawn. Tunables from the follow-camera rows of the spec table. No vehicle-camera mode in this task.
- **Accept:** While `OnFoot`, the camera stays behind the pawn; occluders push it in without clipping (skin); it eases out when clear; look is frame-rate independent; pause freezes the rig. While `Seated`, the rig stays released.
- **Size:** M.

### M2-6 — Interaction framework

- **Depends on:** M2-1; better after M2-2 so the Interact action exists. Dummy target does not need vehicles.
- **Work:** `IInteractable`, query + scoring, single focus, prompt events, press and hold, Begin/End/Cancel, movement lock flag. Query does not run while `Seated`.
- **Accept:** Only the highest-score valid target focuses; leaving range cancels hold; a test pickup can be taken once and then stops focusing; second Begin while busy is ignored.
- **Size:** M.

### M2-7 — Vehicle enter/exit handover

- **Depends on:** M2-3, M2-5, M2-6, and the sandbox vehicle actor the Vehicle engineer will add. That actor implements `IInteractable` and `IVehicleEntry` (including `HandOverInput`, `SuspendInput`, `ResumeInput`, and `ReleaseInput`) and owns the driving controller and the vehicle camera hooks. Gameplay does not build that actor, that controller, or that camera.
- **Work:** Possession handshake, grounded enter, `RequestEnter` / `RequestExit`, transform-ownership rules, deny paths, `ForceExit`, and the seated load path (skip the enter anim, call `HandOverInput`, do not snap the follow rig).
- **Accept:**
  - Grounded interact seats the driver. After `HandOverInput`, driving input moves the vehicle, not the parked pawn, and the follow camera is released.
  - Exit places the pawn at a point the sandbox actor validated, `ReleaseInput` returns input to the on-foot controller, and the follow camera snaps back.
  - Denied enter leaves the player on foot with no handover. Denied exit leaves the player seated: driving control and vehicle camera hooks stay with Vehicle.
  - `ForceExit` from the sandbox actor returns on-foot control and the follow camera.
  - Mid-enter cancel does not leave a reserved seat, a stuck `Entering` state, or a handover that was not released.
- **Size:** L.

### M2-8 — Integration, pause, and tuning pass

- **Depends on:** M2-4, M2-7.
- **Work:** Pause and resume in both sub-modes (seated pause goes through `SuspendInput` / `ResumeInput`). Snap the follow camera on on-foot teleport and on-foot load. Seated load uses the M2-7 handoff and Vehicle’s own camera snap. Data-drive every on-foot parameter in the controller-spec table. A simple debug overlay (speed only if the sandbox actor exposes it for debug, grounded, action state, sub-mode, whether input is handed over). Playtest pass on the on-foot numbers.
- **Accept:** One-page test: spawn, run, jump, interact with a dummy, enter / be driven in / exit the sandbox vehicle, pause and resume in both modes, no stuck states. The overlay is visible in dev builds only. The test does not require Gameplay to render a vehicle camera.
- **Size:** M.

### M2-9 — Stubs for later systems (parallel after M2-1)

- **Depends on:** M2-1.
- **Work:** Empty `IInventory` / `ProgressionService` (flag `CanSprint` / `CanDrive` always true), versioned `ISaveGame` payload shape, no-op `ISerializer`. No UI, no slot files required to pass M2. The payload records a seated vehicle id when the player is seated. It does not embed vehicle-camera tunables.
- **Accept:** Types compile; session can be asked for a payload that includes player pose and optional seated vehicle id; applying an empty payload does not crash. The on-foot controller and the enter check can read progression flags.
- **Size:** S.

## Out of scope for M2

Combat implementation, inventory UI, progression content, real save-slot UI, passenger seats, networking, crouch, slide, first-person, aim-down-sights, water swimming, moving-platform design beyond motor floor velocity.

Also out of scope for Gameplay, including in M2: the driving controller, vehicle physics, and the vehicle camera. Those stay with the Vehicle engineer after the player is seated.

## Open blockers (do not start M2-0 until answered)

1. Chief Architect: engine / language (ADR-0002 is still “no engine”), input-map split between on-foot actions and the handed-over driving devices, character motor ownership, units / up-axis, animation interface, contract module path.
2. Do not treat a missing engine as permission for Gameplay to choose one. Project files wait for an ADR.
3. Vehicle engineer: the sandbox vehicle actor, implementing `IVehicleEntry`, with its driving controller and vehicle camera hooks, so M2-7 is not blocked on a missing counterpart.
