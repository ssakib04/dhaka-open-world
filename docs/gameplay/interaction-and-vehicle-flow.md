# Interaction Framework and Vehicle Enter/Exit

Godot 4.7.x glue around an engine-free entry contract. ADR-001 (`feature/architecture` at `57b2845`) is Owner-approved pending S-0. The method names below do not change, and the signatures do not take Godot types.

**Ruling.** Gameplay owns on-foot control, interaction, and vehicle entry/exit (`IInteractable` / `IVehicleEntry`). Once the player is seated, the Vehicle/Traffic Engineer owns the driving controller and the vehicle camera hooks. Input is handed over through `IVehicleEntry`. The calls are `RequestEnter`, `RequestExit`, `HandOverInput`, `SuspendInput`, `ResumeInput`, and `ReleaseInput`. The Milestone 2 sandbox actor is `DowSandboxVehicle`. Gameplay does not keep a driving loop or a vehicle camera behind that handoff.

Counterpart: `docs/vehicles/06-interface-needs-and-open-questions.md` on `feature/vehicles` (PR #5, read at `8e29fee`). This note does not edit that branch. That file copies this method list and names `DowSandboxVehicle`. §5 is the remaining gap with the Architect, not a second contract.

On-foot body and follow camera: `controller-camera-spec.md`. Session autoload: `architecture.md`.

In Godot the on-foot body is the player `CharacterBody3D`. The query runs in the physics tick against `PhysicsDirectSpaceState3D`. Prompts are a signal to UI glue. `DowSandboxVehicle` is a Vehicle-owned scene or class under `game/modules/vehicle/`. Gameplay calls it. Gameplay does not build it.

## 1. Interaction framework

### Pieces

- `IInteractable` — implemented by world objects (doors, pickups, NPCs, **and vehicles**). Vehicles do not get a parallel prompt path.
- `InteractionQuery` — each physics tick while `InGame`, not paused, and action state is `Locomotion` (or `Airborne` only to cancel). It does not run while `Seated`.

Query (defaults, overridable), metres in Godot space:

- Shape: sphere overlap around the body (`interact_radius` = 2.0 m) then a priority ray from the follow `Camera3D`, length `interact_trace` = 3.0 m, radius 0.1 m.
- Filter: objects implementing `IInteractable`, not blocked by world statics, not the player body.
- Focus: highest score = `dot(view, to_target) * proximity_weight + useline_bonus`. Must be in front of the body (`dot > 0.2`) and currently `CanInteract(player)`.
- One focus at a time. On change, emit `focus_gained` / `focus_lost`. Gameplay does not draw the prompt. It publishes `PromptInfo { action, label, hold }`.

### Start / cancel

- Press `interact` on a focused target: if `HoldSeconds` is 0, `Begin` immediately; otherwise run a hold and `Begin` on completion. Release before completion cancels with no side effects.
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
4. Optional enter animation on the `AnimationTree`; otherwise a short blend (≤ 0.4 s) of the `CharacterBody3D` toward the seat pose. The `SpringArm3D` may follow during this blend. It is still the on-foot camera.
5. **Handoff** (atomic from gameplay’s point of view):
   - Vehicle takes the on-foot body’s transform (attach, park, or hide — Vehicle’s choice, must be reversible). The physics tick on that body stops.
   - The body still exists, parked. Gameplay does not make the vehicle the player `CharacterBody3D`.
   - Player calls `HandOverInput(playerId, seatId)` on `IVehicleEntry`.
   - When it returns, Vehicle owns the driving controller, the driving input, seated look, and the vehicle camera hooks. Gameplay releases the `SpringArm3D` and does not write a drive-control struct.
   - Game session sub-mode → `InVehicle`; action state → `Seated`; possession state → `Seated`.
6. Until `HandOverInput` returns, Vehicle must not simulate driving input and must not enable vehicle camera hooks. If the handshake fails after a grant, Vehicle **must** release the reservation and Player **must** take the on-foot transform back. Input stays with Player.

### Exit (happy path)

1. Player presses `exit_vehicle` (a session action Gameplay keeps; it is not part of the handed-over driving set). Must be `Seated`. `interact` stays free. `horn` is a driving action Vehicle reads after the handover.
2. Player sets `Exiting` and calls `SuspendInput(playerId)`. Vehicle zeros its driving control and holds its camera hooks. It does not drop them yet.
3. Player calls `RequestExit(playerId, seatId, preferredSide)`.
4. Vehicle stops (or holds) per its own policy, computes candidate exit points, **validates** them (capsule fit, not inside geometry, not in traffic volumes it owns), and returns one `ExitGrant { worldPose, yaw, exitAnimHint }` or `Denied`.
5. If denied, Player calls `ResumeInput(playerId)` and returns to `Seated`. Vehicle still owns the driving controller and the camera hooks. Gameplay may retry on the next press. Vehicle should prefer the other side, then a rear point, before denying.
6. On grant, Player calls `ReleaseInput(playerId)`. Vehicle disables the driving controller and the vehicle camera hooks, writes the on-foot pawn to `ExitGrant.worldPose` **once**, then releases transform ownership.
7. Player turns the `CharacterBody3D` physics tick back on, restores on-foot input, snaps the `SpringArm3D` onto that body (see the controller spec), sets session → `OnFoot`, action state → `Locomotion`, possession → `None`.
8. Player calls `OnExitCommitted(playerId)`. Vehicle unreserves the seat and may sit idle.

### Failure and edge cases

| Case | Rule |
|---|---|
| Enter denied (occupied, locked, destroyed, moving too fast) | No state change; no `HandOverInput`. Prompt can show the reason if Vehicle returns a code |
| Player dies / cutscene during `Entering` | Cancel: Vehicle releases the reservation; Player keeps the body transform and the `SpringArm3D`. No handover |
| Cutscene or pause while `Seated` | `SuspendInput`. Handoff stays. Resume with `ResumeInput`. Pause does not make the `SpringArm3D` current |
| Vehicle destroyed while `Seated` | Vehicle raises `ForceExit` with a fallback point (or eject pose). Player calls `ReleaseInput`, accepts the transform Vehicle writes, and restores on-foot control and the `SpringArm3D` |
| Load while seated | The save section includes the seated vehicle `DowId` and seat, in ENU. Load calls `HandOverInput` and skips the enter anim. Vehicle snaps its camera hooks. Gameplay does not snap the `SpringArm3D` onto the vehicle |
| Two players / net | Out of scope. Milestone 2 is one player (`06` §A.10 assumption; the Architect docs do not define a network mode) |

Grounded-only enter avoids mounting from mid-jump. The speed gate is Vehicle’s (`MaxEnterSpeed`); Player does not hardcode it.

## 3. Interface contract with the Vehicle engineer

Neither module includes the other’s scene or GDExtension. Poses that cross this contract are ENU metres, float64 (ADR-007). The GDScript caller converts with `DowCoord` at the boundary and does not store a `Transform3D` inside the struct. `yaw` is radians about ENU up.

M2-7 uses `DowSandboxVehicle`. That actor implements `IInteractable` and this `IVehicleEntry`, and it is the body that receives `HandOverInput`. Gameplay does not build it, its driving controller, or its camera hooks.

### Types

```
SeatId        = Driver | Passenger{n}     // M2: Driver only
PlayerId      = DowId (uint64), not a Node and not a pointer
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
| `OnExitCommitted(playerId)` | Player → Vehicle | Fired after the on-foot body is active again. Vehicle releases the seat |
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
   - `HandOverInput` hands driving input and seated look to Vehicle through this interface. Vehicle’s driving controller is the only consumer. Gameplay does not forward sticks and does not replace the player `CharacterBody3D` with the vehicle.
   - Gameplay keeps `ExitVehicle` and `Pause`. In the InputMap those actions are `exit_vehicle` and `pause`. They are not part of the handover.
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
  |  enable body, snap SpringArm |
  |-- OnExitCommitted --------->|
```

## 4. Open questions the Architect docs leave open

Listed in `architecture.md` §7. The ones that touch this contract:

- S-0 has not pinned the Godot patch, the renderer, or Jolt versus the default physics server. This contract does not wait on that for its method names. The scene that implements `DowSandboxVehicle` does.
- Physics layers for the interaction ray and for Vehicle’s exit capsule are not named in the Architect docs.
- How the parked `CharacterBody3D` sits in the tree (reparent to `Seat_Driver` versus hide in place) is not specified. Transform ownership between `HandOverInput` and `ReleaseInput` is still Vehicle’s.

`MaxEnterSpeed` is still unset. Gameplay does not hardcode it. `Seat_Driver` remains the M2 socket name. Passenger seats are not M2. `SeatId` stays extensible.

## 5. Alignment

`docs/vehicles/06` at `8e29fee` copies this method list and names `DowSandboxVehicle`. Seated look is part of `HandOverInput`. `exit_vehicle` and `pause` stay with Gameplay. Vehicle writes the parked body between `HandOverInput` and `ReleaseInput`. Gameplay does not write the driving control fields. No camera profile is on `EnterGrant`.

That file still says the engine is unselected and that Godot is not an ADR (it cites the bootstrap ADR-0002). ADR-001 on `feature/architecture` at `57b2845` is Owner-approved Godot 4.7.x pending S-0. This note follows ADR-001 for the module map and keeps Godot types out of `IVehicleEntry` signatures, which is the constraint `06` states for the contract itself.

The Architect’s `IVehicle` in INTEGRATION_GUIDELINES §3.3 is a different surface (`request_enter` / `exit` / `set_control`). This file does not switch to it. See `architecture.md` §8.
