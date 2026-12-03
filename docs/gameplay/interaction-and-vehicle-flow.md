# Interaction Framework and Vehicle Enter/Exit

Engine-agnostic. Counterpart: Vehicle engineer (id `2f5008e1-7ae0-47ae-aa89-ba4393fdf5c2`). Player and Gameplay own the request side; Vehicle owns simulation, seats, and exit geometry. Camera stays with Player (see `controller-camera-spec.md`).

## 1. Interaction framework

### Pieces

- `IInteractable` — implemented by world objects (doors, pickups, NPCs, **and vehicles**). Vehicles do not get a parallel prompt path.
- `InteractionQuery` — each tick (while `InGame`, not paused, action state `Locomotion` or `Airborne` if we allow mid-air cancels only), traces from the camera/player.

Query (defaults, overridable):

- Shape: sphere-overlap around the pawn (`interact_radius` = 2.0 m) then a priority trace from the camera through the reticle, length `interact_trace` = 3.0 m, radius 0.1 m.
- Filter: objects implementing `IInteractable`, not blocked by world statics, not the possessed pawn.
- Focus: the candidate with the highest score = `dot(view, to_target) * proximity_weight + useline_bonus`. Must be in front of the pawn (`dot > 0.2`) and currently `CanInteract(player)`.
- One focus at a time. On change, fire `FocusGained` / `FocusLost` so UI can show a prompt. Gameplay does not draw the prompt; it only publishes `PromptInfo { action, label, hold }`.

### Start / cancel

- Press `Interact` on a focused target: if `HoldSeconds` is 0, `Begin` immediately; otherwise run a hold and `Begin` on completion. Release before completion cancels with no side effects.
- `Begin` sets action state to `Interacting` and may lock movement (flag on the interactable; vehicles always lock).
- The interactable calls `End` when its scripted flow finishes (or fails). Player restores `Locomotion` only on `End` or on an explicit `Cancel` (damage, cutscene, forced exit).
- Interactables must be re-entrant-safe: a second `Begin` while busy is rejected.

### Vehicle as an interactable

A driveable vehicle implements `IInteractable` and, additionally, `IVehicleEntry` (the contract in §3). The prompt label is “Enter” (or “Enter as passenger” later). M2 is driver seat only.

## 2. Enter / exit vehicle flow

States on the **Player** side (`VehiclePossession`): `None`, `Entering`, `Driving`, `Exiting`. Independent of `GameStateMachine` (which stays `InGame`).

### Enter (happy path)

1. Player focuses the vehicle and `Begin` succeeds (`CanInteract` true: vehicle accepts a driver, player is `OnFoot` and `Locomotion`, not mid-jump unless coyote/grounded — **must be grounded**).
2. Player sets `Entering`, freezes character input, asks Vehicle `RequestEnter(playerId, Seat.Driver)`.
3. Vehicle reserves the seat, returns `EnterGrant { seatId, seatWorldPose, enterAnimHint, cameraHint }`. If it returns `Denied`, Player aborts, restores `Locomotion`, and shows no possess.
4. Optional enter animation (if Architect animation hook exists); otherwise a short blend (≤ 0.4 s) of the pawn toward the seat pose.
5. **Handoff** (atomic from gameplay’s point of view):
   - Vehicle takes ownership of the player character’s transform (attach / park / hide — Vehicle’s choice, must be reversible).
   - Player unpossesses the on-foot pawn as a *controlled* pawn (it still exists, parked).
   - Vehicle exposes the driveable as the possessed driving target.
   - Player routes the driving action context to Vehicle and switches camera mode to `Vehicle` (blend).
   - Game session sub-mode → `InVehicle`; action state → `Driving`; possession state → `Driving`.
6. Until step 5 completes, Vehicle must not simulate driving input. If the handshake fails after a grant, Vehicle **must** release the reservation; Player **must** take the character transform back.

### Exit (happy path)

1. Player presses `Interact` (or a dedicated `ExitVehicle` action — prefer a dedicated action so Interact is free for horns / radios later). Must be in `Driving`.
2. Player sets `Exiting`, tells Vehicle to drop driving input, and calls `RequestExit(playerId, seatId, preferredSide)`.
3. Vehicle stops (or holds) per its own policy, computes candidate exit points, **validates** them (capsule fit, not inside geo, not in traffic volumes it owns), and returns one `ExitGrant { worldPose, yaw, exitAnimHint }` or `Denied`.
4. If denied, Player stays `Driving` (camera and input unchanged) and may retry next press. Vehicle should prefer the other side, then a rear point, before denying.
5. On grant: camera starts blending to `Follow`. Vehicle releases transform ownership: it places the on-foot pawn at the granted pose (or Player does, using the grant — **agreed rule: Vehicle writes the pawn transform once, then releases ownership**).
6. Player re-possesses the on-foot pawn, restores on-foot input, session → `OnFoot`, action state → `Locomotion`, possession → `None`.
7. Vehicle unreserves the seat and may start sitting idle.

### Failure and edge cases

| Case | Rule |
|---|---|
| Enter denied (occupied, locked, destroyed, moving too fast) | No state change; prompt can show reason if Vehicle returns a code |
| Player dies / cutscene during `Entering` | Cancel: Vehicle releases reservation; Player keeps transform ownership |
| Vehicle destroyed while `Driving` | Vehicle forces `RequestExit` with a fallback point (or eject pose); Player must accept a forced exit |
| Load mid-drive | Snapshot includes `possessedVehicleId` + seat; load path uses `Snap` camera and skips enter anim (see architecture §4) |
| Pause | Possession stays; both sides freeze with `ITime` |
| Two players / net | Out of scope (M2 is single-player) |

Grounded-only enter avoids mounting from mid-jump. Speed gate is Vehicle’s (`MaxEnterSpeed`); Player does not hardcode it.

## 3. Interface contract with the Vehicle engineer

Shared types belong in the contract module (see architecture §2 / open question on `Source/Shared/`). Neither module includes the other’s implementation headers.

### Types

```
SeatId        = Driver | Passenger{n}     // M2: Driver only
PlayerId      = stable id, not a raw pointer
EnterRequest  { playerId, seat: SeatId }
EnterGrant    { seatId, seatWorldPose, enterAnimHint, cameraHint }
EnterDenied   { reason: Occupied | Locked | TooFast | Destroyed | Unavailable }
ExitRequest   { playerId, seatId, preferredSide: Left | Right | Auto }
ExitGrant     { worldPose, yaw, exitAnimHint }
ExitDenied    { reason: NoValidPoint | Busy | Destroyed }
CameraHint    { pivotSocket, suggestedDistance, suggestedHeight }  // optional overrides
TransformOwner = Player | Vehicle
```

### Vehicle must provide (`IVehicleEntry` + driving surface)

| API / event | Direction | Purpose |
|---|---|---|
| `CanEnter(playerId, seat) -> bool` | Player → Vehicle | Focus / prompt; must agree with `RequestEnter` |
| `RequestEnter(...) -> Grant \| Denied` | Player → Vehicle | Reserve seat, start handshake |
| `RequestExit(...) -> Grant \| Denied` | Player → Vehicle | Validate and pick an exit point |
| `ForceExit(playerId, fallbackPose?)` | Vehicle → Player (event) | Destroyed / scripted eject |
| `OnEnterCommitted(playerId, seatId)` | Player → Vehicle | Fired after step 5; Vehicle may now accept drive input |
| `OnExitCommitted(playerId)` | Player → Vehicle | Fired after re-possess; Vehicle releases seat |
| `CancelEnter(playerId)` | Player → Vehicle | Rollback reservation and any attach |
| `GetSeatWorldPose(seatId)` | Player → Vehicle | Camera / attach |
| `GetCameraHint()` | Player → Vehicle | Vehicle cam pivot and suggested boom |
| `GetSpeed()`, `IsReversing()` | Player → Vehicle | Vehicle cam FOV / reverse yaw |
| `SetDrivingInput(DriveInput)` | Player → Vehicle | Routed sticks/buttons while `Driving` only |
| `ClearDrivingInput()` | Player → Vehicle | Entering, exiting, pause, cancel |
| Seat sockets / bones | Vehicle owned | Named, stable: `Seat_Driver`, … |
| Exit probes | Vehicle owned | Local points Vehicle validates in world |

`DriveInput` is a plain struct: `steering`, `throttle`, `brake`, `handbrake`, `look` is **not** included (camera stays on Player).

### Ownership and routing (normative)

1. **Transform of the on-foot pawn**
   - `OnFoot` / `Entering` (before commit): **Player** owns it.
   - `Driving` (after `OnEnterCommitted`): **Vehicle** owns it (attached to seat or hidden at seat). Player must not write the pawn transform.
   - Exit: Vehicle writes the pawn to `ExitGrant.worldPose` **once**, then ownership returns to Player *before* `OnExitCommitted`.
2. **Possess / unpossess**
   - Player is the only module that calls possess / unpossess (or the engine equivalent). Vehicle never possesses the on-foot pawn. Vehicle exposes a controllable driving actor; Player “possesses” it only in the sense of routing input, if the engine requires a possessed pawn.
3. **Input**
   - Player owns the action map and context switch (`OnFoot` vs `Driving`).
   - While `Driving`, move/sprint/jump are ignored by the controller; steering/throttle/brake/handbrake/exit are forwarded via `SetDrivingInput`. Look stays with the camera.
4. **Camera**
   - Player always owns the camera. Vehicle only supplies `CameraHint` and motion signals (`GetSpeed`, `IsReversing`). Mode switch is Player’s (`Follow` ↔ `Vehicle`).
5. **Exit-point validation**
   - Entirely Vehicle’s job (geometry it understands). Player trusts a grant and will capsule-check only as a debug assert, not as a second policy.
6. **Events**
   - Both sides must treat `Request*` as transactional: grant is a reservation, commit is the mutation, cancel/deny rolls back. No silent state change without the matching event.

### Sequence (enter, compact)

```
Player                    Vehicle
  |-- RequestEnter ------->|
  |<------ EnterGrant ------|
  |  (optional anim)        |
  |  unpossess on-foot      |
  |  route input, cam       |
  |-- OnEnterCommitted --->|  Vehicle now owns pawn transform
  |                        |  Vehicle accepts DriveInput
```

## 4. Open questions

For **Chief Architect**:

- Official possess API and whether a hidden parked pawn is legal.
- Animation hook for enter/exit (root motion onto the seat vs warp).
- Collision layers for exit-capsule tests and interaction traces.
- Whether `ExitVehicle` is a first-class input action in the shared map.

For **Vehicle engineer**:

- `MaxEnterSpeed` and whether the vehicle must be nearly stopped to exit.
- Seat socket names and `CameraHint` per vehicle class (car vs rickshaw vs bus).
- Forced-exit policy on explosion / submersion (Dhaka water / flood geometry TBD).
- Passenger seats: not M2, but please keep `SeatId` extensible.
