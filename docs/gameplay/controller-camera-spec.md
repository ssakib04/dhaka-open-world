# Controller and Camera Spec

Engine-agnostic. Defaults assume **1 unit = 1 meter** and a roughly adult human capsule. If the Architect chooses centimeter units (e.g. Unreal), multiply every distance and speed by 100 and keep times and dimensionless values as-is. Yaw is degrees about the world up axis.

Related: `architecture.md` (ownership), `interaction-and-vehicle-flow.md` (vehicle camera handoff).

## 1. Third-person controller

The Player module owns *policy* (speeds, jump rules, slope limits, action state). The actual depenetration, grounding, step-up, and sweep tests live in `ICharacterMotor` (Architect). If the Architect ships a complete motor, these numbers are parameters on that motor, not a second integration loop.

### Locomotion

- Input is a camera-relative 2D move vector, magnitude clamped to 1, rotated onto the ground plane.
- Walk vs run is a held action (`Sprint`), not a toggle, unless a later accessibility setting says otherwise. Analog magnitude in `(walk_threshold, 1]` without sprint is a walk-speed blend, not a run.
- Horizontal velocity is steered with separate accel / decel, higher decel than accel so stops feel tight. Instant direction reversals use decel to zero then accel into the new heading (no snapping).
- Yaw of the character: while moving, rotate toward velocity (or toward camera yaw when the analog is held) at `rotation_rate`. While idle, the body is not slaved to the camera.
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

`PlayerActionState`: `Locomotion`, `Airborne`, `Interacting`, `Driving`. Sprint is ignored in the last three. Jump is ignored in `Interacting` and `Driving`. Movement input is ignored in `Interacting` and `Driving` (Vehicle consumes input in `Driving`).

## 2. Camera

`PlayerCamera` is a mode machine owned by Player in both on-foot and vehicle play. Vehicle never owns the camera; it only publishes a suggested rig (see vehicle contract).

### Modes

| Mode | When | Behavior |
|---|---|---|
| `Follow` | `OnFoot` | Spring arm behind the pawn, look-at a chest/head socket, yaw/pitch from look input |
| `Vehicle` | `InVehicle` | Longer arm, look-at vehicle bounds center (or a socket Vehicle provides), same look input with different clamps and lag |
| `Frozen` | `Paused` | No update |
| `Cinematic` | `Cutscene` | External / scripted; Player does not apply follow logic |
| `Snap` | load / possess / hard teleport | One frame: place at the target pose with zero lag, then return to Follow or Vehicle |

Look input is always camera-owned. Mouse / stick sensitivity are user settings on top of the base rates below, not gameplay tunables.

### Follow camera

- Boom length `follow_distance`, origin offset `follow_pivot_height` above the foot.
- Pitch clamped; yaw free (wraps).
- Position lag (`follow_pos_lag`) and rotation lag (`follow_rot_lag`) are exponential half-times, not lerp alphas (frame-rate independent).
- After a hard direction change, do not orbit through the pawn; the boom rotates around the pivot only.

### Collision

- Each tick, sphere-sweep the boom from pivot to desired camera point with `camera_probe_radius`.
- On hit, pull in to `hit_distance - camera_collision_skin`, never closer than `camera_min_distance`.
- When the occluder clears, ease back out at `camera_return_speed`, do not pop.
- Ignore the possessed pawn, the driven vehicle, and the pawn’s attached extras. Channel set is an Architect decision.
- If fully compressed, keep look-at; do not flip to first-person in M2.

### Vehicle camera

- Same collision path, different distance / height / lag / pitch limits (table below).
- Speed-based extras in M2: FOV widens slightly with speed (`vehicle_fov_speed_ref`, `vehicle_fov_extra`). No motion blur requirement.
- Reverse: if Vehicle reports a reverse gear / negative forward speed, the camera may yaw toward the rear over `vehicle_reverse_yaw_blend` without stealing look input; a manual look overrides until the stick is released.
- Enter / exit: blend boom and pivot from Follow ↔ Vehicle over `camera_mode_blend` after possession flips. Loads and failed enters use `Snap`.

## 3. Tunable parameters

| Parameter | Default | Unit | Used by |
|---|---:|---|---|
| `walk_speed` | 1.6 | m/s | Controller |
| `run_speed` | 5.5 | m/s | Controller |
| `walk_threshold` | 0.4 | 0–1 (input magnitude) | Controller |
| `acceleration` | 18 | m/s² | Controller |
| `deceleration` | 28 | m/s² | Controller |
| `air_control` | 0.25 | 0–1 scale on accel | Controller |
| `rotation_rate` | 540 | deg/s | Controller |
| `jump_speed` | 5.0 | m/s (upward impulse) | Controller |
| `jump_cut_fraction` | 0.4 | 0–1 of remaining up-speed on release | Controller |
| `gravity` | 20.0 | m/s² downward (game, not earth) | Motor / Controller |
| `coyote_time` | 0.12 | s | Controller |
| `jump_buffer` | 0.12 | s | Controller |
| `max_walkable_slope` | 50 | deg from horizontal | Controller / Motor |
| `max_step_height` | 0.4 | m | Motor |
| `slide_on_steep` | false | bool (reserved) | Controller |
| `capsule_radius` | 0.40 | m | Motor |
| `capsule_height` | 1.80 | m | Motor |
| `look_yaw_sensitivity` | 1.0 | scale (user setting) | Camera |
| `look_pitch_sensitivity` | 1.0 | scale (user setting) | Camera |
| `look_yaw_speed` | 120 | deg/s at full stick | Camera |
| `look_pitch_speed` | 90 | deg/s at full stick | Camera |
| `follow_distance` | 4.0 | m | Follow cam |
| `follow_pivot_height` | 1.5 | m | Follow cam |
| `follow_shoulder_offset` | 0.4 | m (right of pivot) | Follow cam |
| `follow_pitch_min` | -40 | deg | Follow cam |
| `follow_pitch_max` | 55 | deg | Follow cam |
| `follow_pos_lag` | 0.08 | s (exp. time constant) | Follow cam |
| `follow_rot_lag` | 0.05 | s | Follow cam |
| `follow_fov` | 70 | deg | Follow cam |
| `camera_probe_radius` | 0.15 | m | Camera collision |
| `camera_collision_skin` | 0.08 | m | Camera collision |
| `camera_min_distance` | 0.6 | m | Camera collision |
| `camera_return_speed` | 8.0 | m/s | Camera collision |
| `vehicle_distance` | 7.5 | m | Vehicle cam |
| `vehicle_pivot_height` | 1.4 | m (above vehicle origin or socket) | Vehicle cam |
| `vehicle_pitch_min` | -20 | deg | Vehicle cam |
| `vehicle_pitch_max` | 40 | deg | Vehicle cam |
| `vehicle_pos_lag` | 0.12 | s | Vehicle cam |
| `vehicle_rot_lag` | 0.10 | s | Vehicle cam |
| `vehicle_fov` | 75 | deg | Vehicle cam |
| `vehicle_fov_extra` | 8 | deg added at `vehicle_fov_speed_ref` | Vehicle cam |
| `vehicle_fov_speed_ref` | 30 | m/s | Vehicle cam |
| `vehicle_reverse_yaw_blend` | 0.35 | s | Vehicle cam |
| `camera_mode_blend` | 0.35 | s | Follow ↔ Vehicle |

All of the above must be data-driven (asset, ini, or scriptable object — Architect chooses the container), not compiled constants, so design can iterate without a code change.

## 4. Acceptance (controller + camera)

- Walk, run, stop, and 180° turn feel stable at 30 and 60+ fps (time-constant lags, no per-frame lerp alphas).
- Jump succeeds during coyote and via the landing buffer; no mid-air second jump.
- Pawn walks slopes `<= 50°` without jitter and treats steeper as walls.
- Follow boom shortens on walls / props and eases out; it never clips through (skin + ignore list).
- Entering a vehicle switches to vehicle cam and blend; exiting restores follow cam. Load / teleport snaps.

## 5. Open questions for the Chief Architect

1. Confirm units (m vs cm) and up-axis so the table can be committed as engine-native numbers.
2. Does `ICharacterMotor` already implement slope projection, step-up, and floor snapping, or must Player do that?
3. Gravity: engine default vs the 20 m/s² game gravity above?
4. Root-motion locomotion vs in-place anims driven by motor speed?
5. Collision channel for the camera probe, and whether translucent or character-only geometry should occlude.
6. Input dead zones and whether look uses raw or accelerated curves — Player setting or engine default?
