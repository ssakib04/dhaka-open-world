# Controller and Camera Spec

Engine-agnostic. No engine is selected ([ADR-0002](../../TECHNICAL_DECISIONS.md)). Defaults assume **1 unit = 1 meter** and a roughly adult human capsule. If the Architect chooses centimeter units, multiply every distance and speed by 100 and keep times and dimensionless values as-is. Yaw is degrees about the world up axis.

This spec is the on-foot controller and the on-foot follow camera. It is not the driving controller and it is not the vehicle camera. Those belong to the Vehicle/Traffic Engineer once the player is seated. The handoff is `IVehicleEntry` in `interaction-and-vehicle-flow.md`.

Related: `architecture.md` (ownership).

## 1. Third-person controller

The Player module owns *on-foot policy* (speeds, jump rules, slope limits, action state). The actual depenetration, grounding, step-up, and sweep tests live in `ICharacterMotor` (Architect). If the Architect ships a complete motor, these numbers are parameters on that motor, not a second integration loop.

The driving controller is out of scope here. After `HandOverInput`, this controller does not read throttle, brake, steer, or seated look.

### Locomotion

- Input is a camera-relative 2D move vector, magnitude clamped to 1, rotated onto the ground plane. The camera is the follow rig in §2.
- Walk vs run is a held action (`Sprint`), not a toggle, unless a later accessibility setting says otherwise. Analog magnitude in `(walk_threshold, 1]` without sprint is a walk-speed blend, not a run.
- Horizontal velocity is steered with separate accel / decel, higher decel than accel so stops feel tight. Instant direction reversals use decel to zero then accel into the new heading (no snapping).
- Yaw of the character: while moving, rotate toward velocity (or toward follow-camera yaw when the analog is held) at `rotation_rate`. While idle, the body is not slaved to the camera.
- Air control scales the same accel by `air_control`, and cannot exceed run speed.

### Jump, coyote, buffer

- Jump is a vertical impulse (`jump_speed`) applied once, not a hold-to-fly. Hold after leaving the ground does not add force; variable jump height comes from cutting upward velocity to `jump_cut_fraction * current_up_speed` on release while still rising.
- **Coyote time**: if the pawn leaves ground without jumping, a jump input still succeeds for `coyote_time` seconds.
- **Jump buffer**: a jump pressed up to `jump_buffer` seconds before landing is consumed on the first grounded frame.
- Only one jump is consumed per airborne period (no double jump in M2).
- Coyote and buffer are ignored while `InVehicle`, `Interacting`, `Paused`, or `Cutscene`.

### Grounding and slopes

- Grounded if the motor reports a floor whose angle from horizontal is `<= max_walkable_slope`.
- Steeper contacts are walls: no floor snap, no coyote refresh, horizontal movement only.
- Along a walkable slope, velocity is projected onto the slope plane so the pawn does not bounce or sink. Downhill speed is capped at run speed; there is no slide in M2 (`slide_on_steep` reserved, default off).
- Step-up height is a motor parameter (`max_step_height`). Player must not teleport over taller ledges.
- Moving platforms (if the motor exposes a floor velocity) add that velocity; M2 does not invent platform code.

### Capsule and collision

Default capsule: radius 0.4 m, height 1.8 m (standing). Crouch is out of M2. The motor owns queries; Player must not change collision channels without Architect sign-off.

### Action-state gates

`PlayerActionState`: `Locomotion`, `Airborne`, `Interacting`, `Seated`. Sprint is ignored in the last three. Jump is ignored in `Interacting` and `Seated`. Movement input is ignored in `Interacting` and `Seated`. While `Seated`, driving input and look have been handed to Vehicle through `IVehicleEntry`; this controller does not consume them.

`Seated` is the on-foot action state after a successful enter. It does not mean this module is driving.

## 2. Camera

`PlayerCamera` is the on-foot follow rig. It runs only while `OnFoot`. Gameplay does not own a vehicle camera and does not apply a vehicle camera profile.

Once the player is seated, Vehicle owns the vehicle camera hooks (pivot, distance, lag, field of view, collision, reverse view, shake, or whatever that module implements). Gameplay releases the follow rig at `HandOverInput` and does not update it again until `ReleaseInput`. Numbers for that seated camera are Vehicle’s. They are not in the table below.

### Modes

| Mode | When | Behavior |
|---|---|---|
| `Follow` | `OnFoot` | Spring arm behind the pawn, look-at a chest/head socket, yaw/pitch from look input |
| `Released` | `InVehicle` | Follow rig is not updated and not displayed. Vehicle camera hooks are active |
| `Frozen` | `Paused` while `OnFoot` | No update. While seated, pause suspends Vehicle through `IVehicleEntry`; this spec does not freeze a vehicle rig |
| `Cinematic` | `Cutscene` | External / scripted. Player does not apply follow logic. A seated cutscene suspends Vehicle’s hooks first |
| `Snap` | on-foot load / possess / hard teleport | One frame: place the follow rig at the target pose with zero lag, then return to `Follow` |

A seated load does not snap this rig. Vehicle acquires its own camera hooks with no blend. See architecture §4.

Look input while `OnFoot` belongs to this follow camera. Mouse / stick sensitivity are user settings on top of the base rates below, not gameplay tunables. Look while seated is part of the handed-over input, not this camera.

### Follow camera

- Boom length `follow_distance`, origin offset `follow_pivot_height` above the foot.
- Pitch clamped; yaw free (wraps).
- Position lag (`follow_pos_lag`) and rotation lag (`follow_rot_lag`) are exponential half-times, not lerp alphas (frame-rate independent).
- After a hard direction change, do not orbit through the pawn; the boom rotates around the pivot only.

### Collision

Runs only while the mode is `Follow` or the single snap frame that returns to `Follow`.

- Each tick, sphere-sweep the boom from pivot to desired camera point with `camera_probe_radius`.
- On hit, pull in to `hit_distance - camera_collision_skin`, never closer than `camera_min_distance`.
- When the occluder clears, ease back out at `camera_return_speed`, do not pop.
- Ignore the possessed on-foot pawn and that pawn’s attached extras. Channel set is an Architect decision.
- On `ReleaseInput`, snap the follow rig to the exited pawn. Do not blend it out from inside the vehicle body. If the snap pose is inside the vehicle, pull to `camera_min_distance` along the follow direction before the next `Follow` tick.
- If fully compressed, keep look-at; do not flip to first-person in M2.

### Vehicle camera hooks (not this camera)

Gameplay’s only camera duty at the seat boundary:

- `HandOverInput` — stop the follow rig (`Released`). Vehicle enables its camera hooks in that same call. Gameplay does not pass a distance, height, field of view, or lag.
- `ReleaseInput` — Vehicle disables those hooks. Gameplay then snaps the follow rig onto the on-foot pawn, as above.
- A failed enter does not call `HandOverInput`, so Vehicle does not enable camera hooks.
- A denied exit does not call `ReleaseInput`. Vehicle’s camera hooks stay as they were.

How the seated camera behaves is a Vehicle contract, not a Gameplay tunable. `docs/vehicles/03-driving-mechanics-m2-cng.md` on `feature/vehicles` already recommends a chase camera; this spec does not restate or replace those numbers.

## 3. Tunable parameters

On-foot controller and follow camera only. No seated-camera row is listed, because Gameplay does not own that camera.

| Parameter | Default | Unit | Used by |
|---|---:|---|---|
| `walk_speed` | 1.6 | m/s | On-foot controller |
| `run_speed` | 5.5 | m/s | On-foot controller |
| `walk_threshold` | 0.4 | 0–1 (input magnitude) | On-foot controller |
| `acceleration` | 18 | m/s² | On-foot controller |
| `deceleration` | 28 | m/s² | On-foot controller |
| `air_control` | 0.25 | 0–1 scale on accel | On-foot controller |
| `rotation_rate` | 540 | deg/s | On-foot controller |
| `jump_speed` | 5.0 | m/s (upward impulse) | On-foot controller |
| `jump_cut_fraction` | 0.4 | 0–1 of remaining up-speed on release | On-foot controller |
| `gravity` | 20.0 | m/s² downward (game, not earth) | Motor / on-foot controller |
| `coyote_time` | 0.12 | s | On-foot controller |
| `jump_buffer` | 0.12 | s | On-foot controller |
| `max_walkable_slope` | 50 | deg from horizontal | On-foot controller / Motor |
| `max_step_height` | 0.4 | m | Motor |
| `slide_on_steep` | false | bool (reserved) | On-foot controller |
| `capsule_radius` | 0.40 | m | Motor |
| `capsule_height` | 1.80 | m | Motor |
| `look_yaw_sensitivity` | 1.0 | scale (user setting) | Follow camera |
| `look_pitch_sensitivity` | 1.0 | scale (user setting) | Follow camera |
| `look_yaw_speed` | 120 | deg/s at full stick | Follow camera |
| `look_pitch_speed` | 90 | deg/s at full stick | Follow camera |
| `follow_distance` | 4.0 | m | Follow camera |
| `follow_pivot_height` | 1.5 | m | Follow camera |
| `follow_shoulder_offset` | 0.4 | m (right of pivot) | Follow camera |
| `follow_pitch_min` | -40 | deg | Follow camera |
| `follow_pitch_max` | 55 | deg | Follow camera |
| `follow_pos_lag` | 0.08 | s (exp. time constant) | Follow camera |
| `follow_rot_lag` | 0.05 | s | Follow camera |
| `follow_fov` | 70 | deg | Follow camera |
| `camera_probe_radius` | 0.15 | m | Follow-camera collision |
| `camera_collision_skin` | 0.08 | m | Follow-camera collision |
| `camera_min_distance` | 0.6 | m | Follow-camera collision |
| `camera_return_speed` | 8.0 | m/s | Follow-camera collision |

All of the above must be data-driven (the Architect chooses the container), not compiled constants, so design can iterate without a code change.

## 4. Acceptance (on-foot controller + follow camera)

- Walk, run, stop, and 180° turn feel stable at 30 and 60+ fps (time-constant lags, no per-frame lerp alphas).
- Jump succeeds during coyote and via the landing buffer; no mid-air second jump.
- Pawn walks slopes `<= 50°` without jitter and treats steeper as walls.
- Follow boom shortens on walls / props and eases out; it never clips through (skin + ignore list).
- After `HandOverInput` the follow rig is released and this module applies no vehicle-camera values. After `ReleaseInput` the follow rig snaps to the on-foot pawn. On-foot load and teleport snap the follow rig. A seated load does not.

## 5. Open questions for the Chief Architect

1. Confirm units (m vs cm) and up-axis so the table can be stored as engine-native numbers. Do not treat this spec as an engine choice.
2. Does `ICharacterMotor` already implement slope projection, step-up, and floor snapping, or must Player do that?
3. Gravity: engine default vs the 20 m/s² game gravity above?
4. Root-motion locomotion vs in-place anims driven by motor speed?
5. Collision channel for the follow-camera probe, and whether translucent or character-only geometry should occlude.
6. Input dead zones and whether on-foot look uses raw or accelerated curves — Player setting or engine default? Seated look is Vehicle’s once input is handed over.
