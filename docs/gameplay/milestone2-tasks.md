# Milestone 2 Task Breakdown

Ready to implement once the Chief Architect chooses the engine and publishes motor / input / animation interfaces. No repo commits until GTA-1’s “repo ready” note; then work lands on `feature/gameplay` via a cloud agent (branch does not exist yet).

Sizing: **S** ≤ 0.5 day, **M** ≈ 1–2 days, **L** ≈ 3–4 days. Estimates assume the Architect interfaces already exist; they do not include engine bootstrap.

## Suggested order

```
M2-0  Engine adapters (blocked on Architect)
  └─ M2-1  Game state machine
       ├─ M2-2  Input contexts + action state
       │    ├─ M2-3  Character movement (walk/run/jump, slopes)
       │    │    └─ M2-4  Animation hook-up (locomotion / jump)
       │    └─ M2-5  Follow camera + collision
       └─ M2-6  Interaction framework
            └─ M2-7  Vehicle enter/exit + vehicle camera
                 └─ M2-8  Integration pass (pause, load snap, tuning data)
M2-9  (parallel, after M2-1) Reserved stubs: inventory, progression, save payload
```

M2-3 and M2-5 can proceed in parallel after M2-2. M2-6 can start after M2-1 and finish prompts against a dummy interactable before vehicles exist. M2-7 needs a Vehicle sandbox actor that implements `IVehicleEntry` (coordinate with Vehicle engineer `2f5008e1-7ae0-47ae-aa89-ba4393fdf5c2`).

## Tasks

### M2-0 — Bind Architect interfaces

- **Depends on:** Engine choice; `IInput`, `ICharacterMotor`, `IAnimation`, `IPhysicsQuery`, `ITime` (and a data-asset convention).
- **Work:** Create `Source/Player/` and `Source/Gameplay/` skeletons, adapters only, no gameplay policy.
- **Accept:** Project compiles; a dummy pawn can be spawned and ticked through the adapters. Units documented (m vs cm).
- **Size:** M (may become L if interfaces arrive late or change).

### M2-1 — Game state machine and session

- **Depends on:** M2-0.
- **Work:** `GameStateMachine`, `GameSession`, states `Boot / MainMenu / Loading / InGame / Paused / Cutscene`, sub-modes `OnFoot / InVehicle`. Pause freezes `ITime`. Illegal transitions rejected.
- **Accept:** Can drive MainMenu → Loading → InGame → Paused → InGame in a test harness; pause stops motor and camera updates; subscribers fire once per transition.
- **Size:** S–M.

### M2-2 — Input contexts and action state

- **Depends on:** M2-1, Architect action map.
- **Work:** Bind `Move`, `Sprint`, `Jump`, `Look`, `Interact`, `Pause`, `ExitVehicle`. Contexts: OnFoot, Driving, Paused, UI. `PlayerActionState` gates (see controller spec).
- **Accept:** Pausing swaps context (move does not leak). Driving context does not move the on-foot motor. Look still reaches the camera in OnFoot and Driving.
- **Size:** S.

### M2-3 — Third-person movement

- **Depends on:** M2-2.
- **Work:** Walk / run, accel / decel, rotation rate, jump impulse + cut, coyote time, jump buffer, slope walk / wall, step-up via motor, air control. All tunables data-driven from the controller-spec table.
- **Accept:**
  - Walk 1.6 m/s, run 5.5 m/s (±5%) on flat ground in meter units (or scaled).
  - Jump works 0.12 s after walking off a ledge and when pressed 0.12 s before landing; no double jump.
  - Walks a 45° slope, fails a 60° slope (given 50° max).
  - 180° reverse uses decel then accel; stable at 30 fps and 60 fps.
- **Size:** L.

### M2-4 — Animation integration

- **Depends on:** M2-3, Architect `IAnimation`.
- **Work:** Feed speed / grounded / jump / falling to the loco graph. No root-motion unless Architect mandates it. Placeholders OK if art is late.
- **Accept:** Idle ↔ walk ↔ run blend without sliding feet worse than the placeholder anims; jump start on takeoff; land on grounding. Does not override motor translation unless root motion is approved.
- **Size:** M.

### M2-5 — Follow camera and collision

- **Depends on:** M2-2 (needs look input and a pawn pivot). Can parallel M2-3.
- **Work:** Follow rig, pitch clamps, time-constant lag, sphere-sweep collision, ease-out, ignore possessed pawn. Tunables from the spec table.
- **Accept:** Camera stays behind the pawn; occluders push it in without clipping (skin); it eases out when clear; look is frame-rate independent; pause freezes the rig.
- **Size:** M.

### M2-6 — Interaction framework

- **Depends on:** M2-1; better after M2-2 so the Interact action exists. Dummy target does not need vehicles.
- **Work:** `IInteractable`, query + scoring, single focus, prompt events, press and hold, Begin/End/Cancel, movement lock flag.
- **Accept:** Only the highest-score valid target focuses; leaving range cancels hold; a test pickup can be taken once and then stops focusing; second Begin while busy is ignored.
- **Size:** M.

### M2-7 — Vehicle enter/exit and vehicle camera

- **Depends on:** M2-3, M2-5, M2-6, and a Vehicle test actor that implements the contract in `interaction-and-vehicle-flow.md`.
- **Work:** Possession handshake, input routing, transform-ownership rules, grounded enter, `RequestEnter` / `RequestExit`, deny paths, vehicle cam + mode blend, `ForceExit`, skip-anim load path hook.
- **Accept:**
  - Grounded interact enters driver seat; camera blends to vehicle; drive input moves the *vehicle*, not the parked pawn.
  - Exit places the pawn at a Vehicle-validated point; camera blends back; on-foot control resumes.
  - Denied enter/exit leaves the previous state intact.
  - Destroyed-vehicle `ForceExit` returns control on foot.
  - Mid-enter cancel does not leave a reserved seat or a stuck `Entering` state.
- **Size:** L.

### M2-8 — Integration, pause, and tuning pass

- **Depends on:** M2-4, M2-7.
- **Work:** Pause during drive; camera snap on teleport/load; data-drive every table parameter; a simple debug overlay (speed, grounded, action state, possession, camera mode). Playtest pass on numbers.
- **Accept:** One-page test: spawn, run, jump, interact with a dummy, enter/drive/exit a test vehicle, pause and resume in both modes, no stuck states. Overlay visible in dev builds only.
- **Size:** M.

### M2-9 — Stubs for later systems (parallel after M2-1)

- **Depends on:** M2-1.
- **Work:** Empty `IInventory` / `ProgressionService` (flag `CanSprint` / `CanDrive` always true), versioned `ISaveGame` payload shape, no-op `ISerializer`. No UI, no slot files required to pass M2.
- **Accept:** Types compile; session can be asked for a payload that includes player pose and optional `possessedVehicleId`; applying an empty payload does not crash. Controller queries progression flags.
- **Size:** S.

## Out of scope for M2

Combat implementation, inventory UI, progression content, real save-slot UI, passenger seats, networking, crouch, slide, first-person, aim-down-sights, water swimming, moving-platform design beyond motor floor velocity.

## Open blockers (do not start M2-0 until answered)

1. Chief Architect: engine / language, input map, character motor ownership, units / up-axis, animation interface, contract module path.
2. GTA-1: “repo ready” and creation of `feature/gameplay` (currently missing; `main` only has `README.md`).
3. Vehicle engineer: sandbox actor + `IVehicleEntry` timeline so M2-7 is not blocked on a missing counterpart.
