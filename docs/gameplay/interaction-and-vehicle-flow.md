# Interaction Framework and Vehicle Enter/Exit

Godot 4.7.x glue around an engine-free entry contract. ADR-001 (`feature/architecture` at `57b2845`) is Owner-approved pending S-0. The method names below do not change, and the signatures do not take Godot types.

**Settled.** Gameplay owns the InputMap, on-foot control, the follow camera, interaction, and entry/exit (`IInteractable` / `IVehicleEntry`). After `HandOverInput` and until `ReleaseInput`, Vehicle owns the driving controller and the vehicle camera hooks. While seated, the vehicle’s `Camera3D` is current and the follow camera is inactive. Gameplay still reads `exit_vehicle` and `pause`. The calls are `RequestEnter`, `RequestExit`, `HandOverInput`, `SuspendInput`, `ResumeInput`, and `ReleaseInput`. `DowVehicle` is the production node. `DowSandboxVehicle` is the Milestone 2 placeholder scene that instances it. Gameplay calls `IVehicleEntry` only. `IVehicle::set_control` is the AI/traffic path. `request_enter` and `exit` are being removed from `IVehicle`.

Counterpart: `docs/vehicles/06-interface-needs-and-open-questions.md` on `feature/vehicles` (PR #5, read at `1dbecbc`). This note does not edit that branch. Vehicle agreed the seated-body rule in that commit. §5 records the two items still Proposed.

On-foot body and follow camera: `controller-camera-spec.md`. Session autoload: `architecture.md`.

In Godot the on-foot body is the player `CharacterBody3D`. The query runs on the 60 Hz physics tick against `PhysicsDirectSpaceState3D`. Prompts are a signal to UI glue. Gameplay does not build `DowVehicle` or `DowSandboxVehicle`.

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
   - Player calls `HandOverInput(playerId, seatId)` on `IVehicleEntry`.
   - On that call, Gameplay disables the player’s `CharacterBody3D`: collision off, physics off, processing off. Gameplay reparents the player’s visual node under the seat `Marker3D` Vehicle exposes. Proposed node name: `SeatDriver`. Vehicle never writes the player node. The body still exists. It is not replaced by `DowVehicle`.
   - When `HandOverInput` returns, Vehicle owns the driving controller, the driving input, seated look, and the vehicle camera hooks. The vehicle’s `Camera3D` is current. The follow `Camera3D` is inactive. Gameplay does not write a drive-control struct.
   - Game session sub-mode → `InVehicle`; action state → `Seated`; possession state → `Seated`.
6. Until `HandOverInput` returns, Vehicle must not simulate driving input and must not make its `Camera3D` current. If the handshake fails after a grant, Vehicle releases the reservation. Gameplay reparents the visual back, re-enables the body, and keeps the follow camera current. Input stays with Player.

### Exit (happy path)

1. Player presses `exit_vehicle` (a session action Gameplay keeps; it is not part of the handed-over driving set). Must be `Seated`. `interact` stays free. `horn` is a driving action Vehicle reads after the handover.
2. Player sets `Exiting` and calls `SuspendInput(playerId)`. Vehicle zeros its driving control and holds its camera hooks. It does not drop them yet.
3. Player calls `RequestExit(playerId, seatId, preferredSide)`.
4. Vehicle stops (or holds) per its own policy and returns `ExitGrant { worldPose, yaw, exitAnimHint }` or `Denied` from `RequestExit`. The pose is the driver-side door first, clearance-checked (capsule fit, not inside geometry, not in a traffic volume Vehicle owns), then the other sides, then a rear point, before a deny.
5. If denied, Player calls `ResumeInput(playerId)` and returns to `Seated`. Vehicle still owns the driving controller and the camera hooks. Gameplay may retry on the next press.
6. On grant, Player calls `ReleaseInput(playerId)`. That call only hands input back: Vehicle drops the driving controller and the vehicle camera hooks. The vehicle `Camera3D` is no longer current. `ReleaseInput` does not write the player node.
7. Gameplay then reparents the visual node back under the `CharacterBody3D`, places that body at `ExitGrant.worldPose` (ENU, through `DowCoord`), turns collision, physics, and processing back on, restores on-foot input, makes the follow `Camera3D` current, and snaps the `SpringArm3D` (see the controller spec). Session → `OnFoot`; action state → `Locomotion`; possession → `None`.
8. Player calls `OnExitCommitted(playerId)`. Vehicle unreserves the seat and may sit idle.

### Failure and edge cases

| Case | Rule |
|---|---|
| Enter denied (occupied, locked, destroyed, moving too fast) | No state change; no `HandOverInput`. Prompt can show the reason if Vehicle returns a code |
| Player dies / cutscene during `Entering` | Cancel: Vehicle releases the reservation; Player keeps the body transform and the `SpringArm3D`. No handover |
| Cutscene or pause while `Seated` | `SuspendInput`. Handoff stays. The visual stays under the seat marker. Resume with `ResumeInput`. Pause does not make the follow `Camera3D` current |
| Vehicle destroyed while `Seated` | Vehicle raises `ForceExit` with a fallback pose. Player calls `ReleaseInput`, reparents the visual back, and places the body at that pose. On-foot control and the follow camera return |
| Load while seated | The save section includes the seated vehicle `DowId` and seat, in ENU. Load disables the body, reparents the visual under the seat `Marker3D`, calls `HandOverInput`, and skips the enter animation. The vehicle `Camera3D` is current. The follow camera stays inactive |
| Two players / net | Out of scope. Milestone 2 is one player (`06` §A.10 assumption; the Architect docs do not define a network mode) |

Grounded-only enter avoids mounting from mid-jump. `RequestEnter` is also refused when vehicle speed is above `MaxEnterSpeed`. That value is owned by Vehicle. Gameplay reads it only to decide the prompt. Proposed default: 1.5 m/s. See the tunables table in `controller-camera-spec.md`.

## 3. Interface contract with the Vehicle engineer

Neither module includes the other’s scene or GDExtension. Poses that cross this contract are ENU metres, float64. `DowCoord` maps (E, N, U) to Godot (x=E, y=U, z=−N). The caller does not store a `Transform3D` inside the struct. `yaw` is radians about ENU up. The integer origin comes from the world manifest. It is not a constant here.

`IVehicleEntry` is settled as the player contract. `IVehicle::set_control` is only how AI/traffic drives. `request_enter` and `exit` are being removed from `IVehicle`.

M2-7 uses `DowSandboxVehicle`, the placeholder scene that instances `DowVehicle`. That scene implements `IInteractable` and this `IVehicleEntry`. Gameplay calls those methods only. Gameplay does not build the node, the driving controller, or the vehicle camera.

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
```

`ExitGrant.worldPose` is returned by `RequestExit`. Vehicle picks it (driver-side door first, clearance-checked, then the other sides). `ReleaseInput` does not write the player. Gameplay applies the pose after it reparents the visual back.

`EnterGrant` carries no camera profile. Gameplay does not apply vehicle-camera distance, height, field of view, or lag.

Gameplay does not write the driving fields. After `HandOverInput`, Vehicle’s driving controller fills `DrivingInput`, which Vehicle defines in `libs/dow_vehicle_api`: throttle, brake, steer, handbrake, horn, gear request, and seated look. AI uses `VehicleControl` through `set_control`. That struct may include horn and does not include look. Gameplay writes neither struct.

### `IVehicleEntry`

| API / event | Direction | Purpose |
|---|---|---|
| `CanEnter(playerId, seat) -> bool` | Player → Vehicle | Focus / prompt; must agree with `RequestEnter` |
| `RequestEnter(...) -> Grant \| Denied` | Player → Vehicle | Reserve the seat. Does not hand input over |
| `HandOverInput(playerId, seatId)` | Player → Vehicle | Seated commit. Vehicle owns the driving controller, driving input, seated look, and vehicle camera hooks. Its `Camera3D` becomes current. Vehicle may simulate driving only after this returns. Gameplay parks the body as in §2 |
| `SuspendInput(playerId)` | Player → Vehicle | Pause, cutscene, or exit in progress. Vehicle zeros driving control and holds camera hooks. Seat and handoff remain |
| `ResumeInput(playerId)` | Player → Vehicle | Exit was denied, or pause/cutscene ended, and the player is still seated |
| `RequestExit(...) -> Grant \| Denied` | Player → Vehicle | Returns `ExitGrant.worldPose` or a deny. Driver-side door first, clearance-checked, then other sides. Call `SuspendInput` first |
| `ReleaseInput(playerId)` | Player → Vehicle | Hands input back only. Drops the driving controller and the camera hooks. Does not write the player node |
| `ForceExit(playerId, fallbackPose?)` | Vehicle → Player (event) | Destroyed / scripted eject. Player calls `ReleaseInput`, then places the body. Vehicle does not write the player node |
| `OnExitCommitted(playerId)` | Player → Vehicle | Fired after the on-foot body is active again. Vehicle releases the seat |
| `CancelEnter(playerId)` | Player → Vehicle | Rollback a reservation and any attach. Illegal after `HandOverInput` without an exit |
| `GetSeatWorldPose(seatId)` | Player → Vehicle | Enter animation / attach, before handover |
| Seat `Marker3D` | Vehicle owned | Gameplay reparents the visual under it. Proposed node name: `SeatDriver` |
| Exit probes | Vehicle owned | Local points Vehicle validates in world |

Removed from this contract, because they described a Gameplay-owned vehicle camera or a Gameplay-owned drive loop: `SetDrivingInput`, `ClearDrivingInput`, `GetCameraHint`, `GetSpeed`, and `IsReversing`. Vehicle may still compute speed and reverse inside its own camera hooks. Gameplay does not poll them to drive a camera.

### Ownership while driving (normative)

These rules apply after `HandOverInput` and before `ReleaseInput`.

1. **On-foot body** (agreed, `docs/vehicles/06` at `1dbecbc`)
   - `OnFoot` / `Entering` (before `HandOverInput`): Gameplay owns the `CharacterBody3D` and its visual.
   - `Seated`: Gameplay disables that body (collision, physics, processing off) and reparents the visual under Vehicle’s seat `Marker3D`. Vehicle never writes the player node. The visual moves because it is parented to the marker.
   - Exit: `RequestExit` has already returned `ExitGrant.worldPose`. `ReleaseInput` only hands input back. Gameplay then reparents the visual and places the body at that pose, before `OnExitCommitted`.
   - Proposed marker name, pending Architect and Vehicle agreement: `SeatDriver` (PascalCase). `06` still leaves `seat_driver` versus `Seat_Driver` open.
2. **Vehicle body transform**
   - Always Vehicle’s. Gameplay does not integrate it, before or after the handover.
3. **Input**
   - Before `HandOverInput`, Player owns on-foot input. Vehicle must ignore driving devices. AI/traffic uses `IVehicle::set_control`, not this contract.
   - `HandOverInput` hands driving input and seated look to Vehicle. Vehicle’s driving controller is the only consumer of those actions. Gameplay does not forward sticks and does not replace the player `CharacterBody3D` with `DowVehicle`.
   - Gameplay keeps `ExitVehicle` and `Pause`. In the InputMap those actions are `exit_vehicle` and `pause`. They are not part of the handover.
   - `SuspendInput` / `ResumeInput` / `ReleaseInput` are the only ways Gameplay changes that input ownership after the handover.
4. **Camera**
   - `OnFoot` / `Entering`: the follow `Camera3D` is current.
   - `Seated`: Vehicle’s `Camera3D` is current. The follow camera is inactive.
   - After `ReleaseInput`: the follow `Camera3D` is current again and the spring arm snaps to the body. The vehicle camera is not current.
5. **Exit-point validation**
   - Entirely Vehicle’s job, done inside `RequestExit`. Driver-side door first, then the other sides, then a rear point. Clearance is capsule fit, not inside geometry, and not in a traffic volume Vehicle owns. Gameplay places the body at the granted pose and does not run a second policy. A capsule check in debug builds is an assert only.
6. **Events**
   - `RequestEnter` is a reservation. `HandOverInput` is the mutation. `CancelEnter` rolls a reservation back only before that call.
   - `RequestExit` is a query. `ReleaseInput` is the mutation. A deny rolls nothing forward; `ResumeInput` continues the seated handoff.

### Sequence (enter, compact)

```
Player                         Vehicle
  |-- RequestEnter ------------>|
  |<------ EnterGrant -----------|
  |  (optional anim)             |
  |-- HandOverInput ------------>|  driving controller, driving input,
  |  disable body                |  and vehicle Camera3D are Vehicle's
  |  reparent visual to Marker3D |
  |  follow Camera3D inactive    |
```

Exit, after a grant:

```
Player                         Vehicle
  |-- SuspendInput ------------>|
  |-- RequestExit ------------->|
  |<------ ExitGrant ------------|
  |-- ReleaseInput ------------>|  vehicle Camera3D off
  |  reparent visual, place body |
  |  follow Camera3D current    |
  |-- OnExitCommitted --------->|
```

## 4. Open question

**Q4b** (macOS version and free disk) is still unanswered. See `architecture.md` §7.

Passenger seats are not M2. `SeatId` stays extensible. Physics layers for the interaction ray and the exit capsule are not named in the Architect docs at `57b2845`.

Still Proposed, not yet agreed:

- Marker node name `SeatDriver`. Vehicle’s note at `1dbecbc` leaves `seat_driver` versus `Seat_Driver` open.
- `MaxEnterSpeed` 1.5 m/s. That same note still says the value is unset.

## 5. Agreed seated-body rule

`docs/vehicles/06` at `1dbecbc` agrees this rule. Vehicle exposes a seat `Marker3D`. On `HandOverInput`, Gameplay disables the `CharacterBody3D` and reparents the visual under the marker. Vehicle never writes the player node. `RequestExit` returns `ExitGrant.worldPose`. `ReleaseInput` only hands input back. Gameplay then reparents the visual and places the player at that pose.

The same commit also keeps `IVehicleEntry` for the player, `set_control` for AI/traffic, `DowSandboxVehicle` instancing `DowVehicle`, and the vehicle `Camera3D` current while the follow camera is inactive. `DrivingInput` stays Vehicle’s struct. Gameplay does not write it. `feature/architecture` at `57b2845` has not been edited to this text yet.
