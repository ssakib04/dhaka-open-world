# Interaction Framework and Vehicle Enter/Exit

Engine-agnostic. No engine is selected ([ADR-0002](../../TECHNICAL_DECISIONS.md)).

**Ruling.** Gameplay owns on-foot control, interaction, and vehicle entry/exit (`IInteractable` / `IVehicleEntry`). Once the player is seated, the Vehicle/Traffic Engineer owns the driving controller and the vehicle camera hooks. Input for those is handed over through `IVehicleEntry`. Gameplay does not keep a driving control loop or a vehicle camera behind that handoff.

Counterpart: Vehicle engineer (id `2f5008e1-7ae0-47ae-aa89-ba4393fdf5c2`). Their interface note is `docs/vehicles/06-interface-needs-and-open-questions.md` on `feature/vehicles` (PR #5). This note does not edit that branch. Current `06` records the same seated hand-off. §5 lists what that note still does not spell out.

On-foot control and the follow camera: `controller-camera-spec.md`. Session states: `architecture.md`.

## 1. Interaction framework

### Pieces

- `IInteractable` — implemented by world objects (doors, pickups, NPCs, **and vehicles**). Vehicles do not get a parallel prompt path.
- `InteractionQuery` — each tick while `InGame`, not paused, and action state is `Locomotion` (or `Airborne` only to cancel). It does not run while `Seated`.

Query (defaults, overridable):

- Shape: sphere-overlap around the pawn (`interact_radius` = 2.0 m) then a priority trace from the follow camera through the reticle, length `interact_trace` = 3.0 m, radius 0.1 m.
- Filter: objects implementing `IInteractable`, not blocked by world statics, not the possessed pawn.
- Focus: the candidate with the highest score = `dot(view, to_target) * proximity_weight + useline_bonus`. Must be in front of the pawn (`dot > 0.2`) and currently `CanInteract(player)`.
- One focus at a time. On change, fire `FocusGained` / `FocusLost` so UI can show a prompt. Gameplay does not draw the prompt; it only publishes `PromptInfo { action, label, hold }`.

### Start / cancel

- Press `Interact` on a focused target: if `HoldSeconds` is 0, `Begin` immediately; otherwise run a hold and `Begin` on completion. Release before completion cancels with no side effects.
- `Begin` sets action state to `Interacting` and may lock movement (flag on the interactable; vehicles always lock).
- The interactable calls `End` when its scripted flow finishes (or fails). Player restores `Locomotion` only on `End` or on an explicit `Cancel` (damage, cutscene, forced exit).
- Interactables must be re-entrant-safe: a second `Begin` while busy is rejected.

### Vehicle as an interactable

A driveable vehicle implements `IInteractable` and, additionally, `IVehicleEntry` (§3). The prompt label is “Enter” (or “Enter as passenger” later). M2 is driver seat only. Entry and exit stay on this interface even after the driving controller belongs to Vehicle.

## 2. Enter / exit vehicle flow

States on the **Player** side (`VehiclePossession`): `None`, `Entering`, `Seated`, `Exiting`. Independent of `GameStateMachine` (which stays `InGame`).

`Seated` means the player is in the seat and `HandOverInput` has returned. It does not mean Gameplay is driving or owning the vehicle camera.

### Enter (happy path)

1. Player focuses the vehicle and `Begin` succeeds (`CanInteract` true: vehicle accepts a driver, player is `OnFoot` and `Locomotion`, **must be grounded**).
2. Player sets `Entering`, freezes on-foot input, and calls `RequestEnter(playerId, Seat.Driver)`.
3. Vehicle reserves the seat and returns `EnterGrant { seatId, seatWorldPose, enterAnimHint }`. If it returns `Denied`, Player aborts, restores `Locomotion`, and does not hand input over.
4. Optional enter animation (if an Architect animation hook exists); otherwise a short blend (≤ 0.4 s) of the pawn toward the seat pose. The follow camera may follow the pawn during this blend. It is still the on-foot rig.
5. **Handoff** (atomic from gameplay’s point of view):
   - Vehicle takes ownership of the on-foot pawn’s transform (attach, park, or hide — Vehicle’s choice, must be reversible).
   - Player stops possessing the on-foot pawn. The pawn still exists, parked. Gameplay does not possess the vehicle.
   - Player calls `HandOverInput(playerId, seatId)` on `IVehicleEntry`.
   - That call is the input handover. When it returns, Vehicle owns the driving controller, the driving input, and the vehicle camera hooks. Gameplay releases the follow rig and does not write a drive-control struct.
   - Game session sub-mode → `InVehicle`; action state → `Seated`; possession state → `Seated`.
6. Until `HandOverInput` returns, Vehicle must not simulate driving input and must not enable vehicle camera hooks. If the handshake fails after a grant, Vehicle **must** release the reservation and Player **must** take the on-foot transform back. Input stays with Player.

### Exit (happy path)

1. Player presses `ExitVehicle` (a session action Gameplay keeps; it is not part of the handed-over driving set). Must be `Seated`. `Interact` stays free for later in-vehicle uses such as a horn, which Vehicle reads after the handover.
2. Player sets `Exiting` and calls `SuspendInput(playerId)`. Vehicle zeros its driving control and holds its camera hooks. It does not drop them yet.
3. Player calls `RequestExit(playerId, seatId, preferredSide)`.
4. Vehicle stops (or holds) per its own policy, computes candidate exit points, **validates** them (capsule fit, not inside geometry, not in traffic volumes it owns), and returns one `ExitGrant { worldPose, yaw, exitAnimHint }` or `Denied`.
5. If denied, Player calls `ResumeInput(playerId)` and returns to `Seated`. Vehicle still owns the driving controller and the camera hooks. Gameplay may retry on the next press. Vehicle should prefer the other side, then a rear point, before denying.
6. On grant, Player calls `ReleaseInput(playerId)`. Vehicle disables the driving controller and the vehicle camera hooks, writes the on-foot pawn to `ExitGrant.worldPose` **once**, then releases transform ownership.
7. Player re-possesses the on-foot pawn, restores on-foot input, snaps the follow camera onto that pawn (see the controller spec), sets session → `OnFoot`, action state → `Locomotion`, possession → `None`.
8. Player calls `OnExitCommitted(playerId)`. Vehicle unreserves the seat and may sit idle.

### Failure and edge cases

| Case | Rule |
|---|---|
| Enter denied (occupied, locked, destroyed, moving too fast) | No state change; no `HandOverInput`. Prompt can show the reason if Vehicle returns a code |
| Player dies / cutscene during `Entering` | Cancel: Vehicle releases the reservation; Player keeps the on-foot transform and the follow camera. No handover |
| Cutscene or pause while `Seated` | `SuspendInput`. Handoff stays. Resume with `ResumeInput`. Pause does not return the follow camera |
| Vehicle destroyed while `Seated` | Vehicle raises `ForceExit` with a fallback point (or eject pose). Player `ReleaseInput`s, accepts the pawn transform Vehicle writes, and restores on-foot control and the follow camera |
| Load while seated | Snapshot includes seated vehicle id + seat. Load calls `HandOverInput` and skips the enter anim. Vehicle snaps its camera hooks; Gameplay does not snap the follow rig onto the vehicle |
| Two players / net | Out of scope (M2 is single-player) |

Grounded-only enter avoids mounting from mid-jump. The speed gate is Vehicle’s (`MaxEnterSpeed`); Player does not hardcode it.

## 3. Interface contract with the Vehicle engineer

Shared types belong in the contract module (see architecture §2 / open question on `Source/Shared/`). Neither module includes the other’s implementation code.

M2-7 uses the sandbox vehicle actor the Vehicle engineer will add. That actor implements `IInteractable` and this `IVehicleEntry`, and it is the first body that receives `HandOverInput`. Gameplay does not build a stand-in driving controller or a stand-in vehicle camera for that test.

### Types

```
SeatId        = Driver | Passenger{n}     // M2: Driver only
PlayerId      = stable id, not a raw pointer
EnterRequest  { playerId, seat: SeatId }
EnterGrant    { seatId, seatWorldPose, enterAnimHint }
EnterDenied   { reason: Occupied | Locked | TooFast | Destroyed | Unavailable }
ExitRequest   { playerId, seatId, preferredSide: Left | Right | Auto }
ExitGrant     { worldPose, yaw, exitAnimHint }
ExitDenied    { reason: NoValidPoint | Busy | Destroyed }
TransformOwner = Player | Vehicle
```

`EnterGrant` carries no camera profile. Gameplay does not apply vehicle-camera distance, height, field of view, or lag.

Gameplay does not define the driving control struct. After `HandOverInput`, Vehicle’s driving controller fills its own control state from the devices it now owns. The vehicle architecture draft currently sketches that state as throttle, brake, steer, handbrake, horn, and a gear request. This contract does not copy or freeze that sketch. Gameplay never writes those fields.

### `IVehicleEntry`

| API / event | Direction | Purpose |
|---|---|---|
| `CanEnter(playerId, seat) -> bool` | Player → Vehicle | Focus / prompt; must agree with `RequestEnter` |
| `RequestEnter(...) -> Grant \| Denied` | Player → Vehicle | Reserve the seat. Does not hand input over |
| `HandOverInput(playerId, seatId)` | Player → Vehicle | Seated commit. Vehicle owns the driving controller, driving input, seated look, and vehicle camera hooks. Vehicle may simulate driving only after this returns |
| `SuspendInput(playerId)` | Player → Vehicle | Pause, cutscene, or exit in progress. Vehicle zeros driving control and holds camera hooks. Seat and handoff remain |
| `ResumeInput(playerId)` | Player → Vehicle | Exit was denied, or pause/cutscene ended, and the player is still seated |
| `ReleaseInput(playerId)` | Player → Vehicle | Exit committed or `ForceExit`. Vehicle drops the driving controller and the camera hooks |
| `RequestExit(...) -> Grant \| Denied` | Player → Vehicle | Validate and pick an exit point. Call `SuspendInput` first |
| `ForceExit(playerId, fallbackPose?)` | Vehicle → Player (event) | Destroyed / scripted eject. Player must `ReleaseInput` and take the pawn back |
| `OnExitCommitted(playerId)` | Player → Vehicle | Fired after re-possess. Vehicle releases the seat |
| `CancelEnter(playerId)` | Player → Vehicle | Rollback a reservation and any attach. Illegal after `HandOverInput` without an exit |
| `GetSeatWorldPose(seatId)` | Player → Vehicle | Enter animation / attach, before handover |
| Seat sockets / bones | Vehicle owned | Named, stable: `Seat_Driver`, … |
| Exit probes | Vehicle owned | Local points Vehicle validates in world |

Removed from this contract, because they described a Gameplay-owned vehicle camera or a Gameplay-owned drive loop: `SetDrivingInput`, `ClearDrivingInput`, `GetCameraHint`, `GetSpeed`, and `IsReversing`. Vehicle may still compute speed and reverse inside its own camera hooks. Gameplay does not poll them to drive a camera.

### Ownership while driving (normative)

These rules apply after `HandOverInput` and before `ReleaseInput`.

1. **On-foot pawn transform**
   - `OnFoot` / `Entering` (before `HandOverInput`): **Player** owns it.
   - `Seated`: **Vehicle** owns it (attached to the seat, or hidden at the seat). Player must not write it.
   - Exit: Vehicle writes `ExitGrant.worldPose` **once** inside `ReleaseInput`, then ownership returns to Player before `OnExitCommitted`.
2. **Vehicle body transform**
   - Always Vehicle’s. Gameplay does not integrate it, before or after the handover.
3. **Input**
   - Before `HandOverInput`, Player owns on-foot input. Vehicle must ignore driving devices.
   - `HandOverInput` hands driving input and seated look to Vehicle through this interface. Vehicle’s driving controller is the only consumer. Gameplay does not forward sticks and does not possess the vehicle to obtain them.
   - Gameplay keeps `ExitVehicle` and `Pause`. Those are not driving controls and are not part of the handover.
   - `SuspendInput` / `ResumeInput` / `ReleaseInput` are the only ways Gameplay changes that ownership after the handover.
4. **Camera**
   - `OnFoot` / `Entering`: Player owns the follow camera.
   - `Seated`: Vehicle owns the vehicle camera hooks. The follow rig is `Released` and applies no vehicle profile.
   - After `ReleaseInput`: Player snaps the follow camera onto the on-foot pawn. Vehicle’s hooks are off.
5. **Exit-point validation**
   - Entirely Vehicle’s job. Player trusts a grant and will capsule-check only as a debug assert, not as a second policy.
6. **Events**
   - `RequestEnter` is a reservation. `HandOverInput` is the mutation. `CancelEnter` rolls a reservation back only before that call.
   - `RequestExit` is a query. `ReleaseInput` is the mutation. A deny rolls nothing forward; `ResumeInput` continues the seated handoff.

### Sequence (enter, compact)

```
Player                         Vehicle
  |-- RequestEnter ------------>|
  |<------ EnterGrant -----------|
  |  (optional anim)             |
  |  park on-foot pawn           |
  |  release follow camera       |
  |-- HandOverInput ------------>|  driving controller, driving input,
  |                              |  and vehicle camera hooks are Vehicle's
```

Exit, after a grant:

```
Player                         Vehicle
  |-- SuspendInput ------------>|
  |-- RequestExit ------------->|
  |<------ ExitGrant ------------|
  |-- ReleaseInput ------------>|  hooks off; pawn written once
  |  repossess, snap follow cam  |
  |-- OnExitCommitted --------->|
```

## 4. Open questions

For **Chief Architect**:

- Whether a hidden parked pawn is legal without an engine possess call on that pawn. Gameplay will not possess the vehicle to make driving work.
- Animation hook for enter/exit (root motion onto the seat vs warp).
- Collision layers for exit-capsule tests and the on-foot interaction trace.
- Confirm `ExitVehicle` and `Pause` can stay on Gameplay’s context after `HandOverInput`, while driving devices move to Vehicle.

For **Vehicle engineer**:

- Implement `IVehicleEntry` on the sandbox vehicle actor you add, including `HandOverInput` / `SuspendInput` / `ResumeInput` / `ReleaseInput`. The driving controller and the vehicle camera hooks start and stop on those calls.
- `MaxEnterSpeed`, and whether the vehicle must be nearly stopped to exit.
- Seat socket names (`Seat_Driver` is the M2 name requested here).
- Forced-exit policy on destruction / submersion (water and flood geometry are still open).
- Passenger seats are not M2. Keep `SeatId` extensible.
- `06` already records this hand-off. It does not yet name `HandOverInput`, `SuspendInput`, `ResumeInput`, or `ReleaseInput`. Those names are this contract’s spelling of the same `IVehicleEntry` hand-off.

## 5. Alignment with `docs/vehicles/06`

Read from `feature/vehicles` after that branch recorded the orchestrator decision (`06-interface-needs-and-open-questions.md`, driving hand-off and §A.8 “Input and camera — decided”). Not edited here.

Agreed, and reflected above:

- Gameplay owns on-foot control, interaction, and entry/exit (`IInteractable` / `IVehicleEntry`).
- Once the player is seated, Vehicle owns the driving controller and the vehicle camera hooks.
- Input is handed over through `IVehicleEntry`. Vehicle does not run the driving controller before that call.
- No camera profile is passed from Vehicle into a Gameplay camera. The earlier gameplay table of seated-camera distances and fields of view is withdrawn.

Not a contradiction, but not written in `06`, so the parent can still flag it:

- **Method names.** `06` says the hand-off is `IVehicleEntry` and does not list `HandOverInput`, `SuspendInput`, `ResumeInput`, `ReleaseInput`, `RequestEnter`, or `RequestExit`. This contract uses those names. If Vehicle meant one unnamed call, these four input methods are extra surface.
- **What “input” includes.** `06` does not say whether seated look is part of the hand-off. This contract includes seated look, because the vehicle camera hooks are Vehicle’s, and keeps `ExitVehicle` and `Pause` on Gameplay.
- **Pawn transform.** `06` does not say who writes the parked on-foot pawn. This contract gives that transform to Vehicle only between `HandOverInput` and `ReleaseInput`.
- **Sandbox actor.** `06` does not name the sandbox vehicle actor M2-7 depends on. The vehicle driving note asks for a test scene, not that actor by name.
- **Single-player.** `06` §A.10 still asks whether the game is single-player only. This pack assumes Milestone 2 is single-player offline.

Seated-camera numbers (chase distance, field of view, shake) stay in the vehicle driving note as that module’s proposals. This pack does not copy them.
