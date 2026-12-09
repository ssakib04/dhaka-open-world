# Controller and Camera Spec

Godot 4.7.x. On-foot controller and follow camera only. Gameplay owns character movement and the InputMap (`game/project.godot`). The driving controller and the vehicle camera hooks belong to Vehicle after `HandOverInput` (`interaction-and-vehicle-flow.md`).

ADR-001 is Owner-approved pending S-0. S-0 pins the latest 4.7.x stable at spike time and chooses Forward+ or Mobile by criterion C2. This camera uses `SpringArm3D` and `Camera3D`, which both renderers provide. Distances are metres. Angles stored in `game/config/player.json` are radians (INTEGRATION_GUIDELINES §2). Godot’s `Camera3D.fov` property is degrees; the glue converts. Godot’s `floor_max_angle` is radians. `DowCoord` maps contract (E, N, U) to Godot (x=E, y=U, z=−N). The world origin is the manifest’s integer EPSG:32646 origin, not a constant in this spec.

Movement runs in `_physics_process` on a `CharacterBody3D`. Gameplay sets the physics tick to 60 Hz and `max_physics_steps_per_frame` to 4 in `project.godot` (Proposed; S-0 verifies). The follow camera interpolates in `_process`. No per-frame integration of the body.

## 1. On-foot body

Scene: `game/modules/gameplay/player/player.tscn`. Root `CharacterBody3D`, collision `CapsuleShape3D` radius `capsule_radius`, height `capsule_height` (Godot 4 full height). Policy script `player_body.gd`. The engine moves the body with `move_and_slide()`. This script sets `velocity` and the floor limit. It does not run a second integrator.

`floor_max_angle` = `max_walkable_slope`. Step-up uses the body’s floor snap and a max step of `max_step_height`. Crouch is out of M2.

### Locomotion

- Read `move_forward`, `move_back`, `move_left`, `move_right` from the InputMap. Build a camera-relative XZ vector, length clamped to 1. Camera yaw is the follow camera’s Godot yaw (about Y).
- `sprint` is held, not a toggle, unless a later accessibility setting says otherwise. Magnitude in `(walk_threshold, 1]` without sprint is a walk-speed blend.
- Separate accel and decel. Decel is higher. A reversal decels to zero, then accels. No snap turn.
- While moving, yaw the body toward velocity at `rotation_rate`. While idle, do not slave the body to the camera.
- In the air, scale accel by `air_control`. Do not exceed run speed.

### Jump, coyote, buffer

- `jump` adds `jump_speed` once on the Y axis. It is not hold-to-fly. Releasing `jump` while rising sets upward speed to `jump_cut_fraction` times the current upward speed.
- Coyote: `jump` still works for `coyote_time` after leaving the floor without having jumped.
- Buffer: `jump` pressed up to `jump_buffer` before landing fires on the first floored physics frame.
- One jump per airborne period.
- Ignore coyote and buffer while `InVehicle`, `Interacting`, `Paused`, or `Cutscene`.

### Slopes

- Floored when `is_on_floor()` and the floor angle from horizontal is `<= max_walkable_slope`.
- Steeper contacts are walls: no floor snap, no coyote refresh.
- Project horizontal velocity onto the walkable floor so the body does not bounce. Downhill speed caps at run speed. `slide_on_steep` stays false in M2.
- Do not teleport over a step taller than `max_step_height`.

### Action state

`Locomotion`, `Airborne`, `Interacting`, `Seated`. Sprint is ignored in the last three. Jump is ignored in `Interacting` and `Seated`. This script ignores movement input in `Interacting` and `Seated`. While `Seated`, driving actions and look are not read here. `Seated` does not mean this script is driving.

Gravity for this body is `gravity` (m/s² downward), applied in the physics tick. That replaces the project default for the player body only.

## 2. Follow camera

`SpringArm3D` plus `Camera3D`, child of the body, script `follow_camera.gd`. Active only while `OnFoot`. It is not a vehicle camera.

`spring_length` = `follow_distance`. The arm’s origin is `follow_pivot_height` above the feet, plus `follow_shoulder_offset` on the body’s right. Collision is the spring arm’s shape sweep (margin `camera_collision_skin`, never closer than `camera_min_distance`). The mask ignores the player body. Ease-out when the hit clears is GDScript on the arm, at `camera_return_speed`, so the arm does not pop. If the arm is fully compressed, stay third person.

The arm’s lag times are exponential half-times in seconds (`follow_pos_lag`, `follow_rot_lag`), applied in `_process` to the interpolated body pose. They are not per-frame lerp alphas. Pitch is clamped. Yaw wraps. Look input is `look_*` actions and mouse motion, scaled by the sensitivity settings.

| Mode | When | Behavior |
|---|---|---|
| `Follow` | `OnFoot` | `SpringArm3D` in `_process` |
| `Released` | `InVehicle` | Follow `Camera3D` is inactive and not current. The vehicle’s `Camera3D` is current |
| `Frozen` | `Paused` while `OnFoot` | No `_process` update. While seated, `SuspendInput` holds Vehicle’s hooks; this arm does not |
| `Cinematic` | `Cutscene` | Another `Camera3D` is current |
| `Snap` | on-foot load, spawn, teleport | One render frame: arm at the target pose, zero lag, then `Follow` |

A seated load does not snap this arm. `HandOverInput` makes this `Camera3D` inactive. `ReleaseInput` makes it current again and snaps it onto the body after Gameplay has placed that body at the exit pose. Do not blend it out from inside the vehicle. If the snap pose starts inside the vehicle, pull out to `camera_min_distance` along the follow direction before the next `Follow` frame.

Failed enter does not call `HandOverInput`. Denied exit does not call `ReleaseInput`.

## 3. Tunables

`game/config/player.json`. SI. Angles in radians. Degree figures are the design check, not a second unit system.

| Parameter | Default | Unit | Used by |
|---|---:|---|---|
| `walk_speed` | 1.6 | m/s | Body |
| `run_speed` | 5.5 | m/s | Body |
| `walk_threshold` | 0.4 | 0–1 | Body |
| `acceleration` | 18 | m/s² | Body |
| `deceleration` | 28 | m/s² | Body |
| `air_control` | 0.25 | 0–1 | Body |
| `rotation_rate` | 9.4248 | rad/s (540°/s) | Body |
| `jump_speed` | 5.0 | m/s | Body |
| `jump_cut_fraction` | 0.4 | 0–1 | Body |
| `gravity` | 20.0 | m/s² | Body |
| `coyote_time` | 0.12 | s | Body |
| `jump_buffer` | 0.12 | s | Body |
| `max_walkable_slope` | 0.8727 | rad (50°) | `floor_max_angle` |
| `max_step_height` | 0.4 | m | Body |
| `slide_on_steep` | false | bool | Body |
| `capsule_radius` | 0.40 | m | CapsuleShape3D |
| `capsule_height` | 1.80 | m | CapsuleShape3D |
| `look_yaw_sensitivity` | 1.0 | scale | Follow camera |
| `look_pitch_sensitivity` | 1.0 | scale | Follow camera |
| `look_yaw_speed` | 2.0944 | rad/s (120°/s at full stick) | Follow camera |
| `look_pitch_speed` | 1.5708 | rad/s (90°/s at full stick) | Follow camera |
| `follow_distance` | 4.0 | m | SpringArm3D |
| `follow_pivot_height` | 1.5 | m | SpringArm3D |
| `follow_shoulder_offset` | 0.4 | m | SpringArm3D |
| `follow_pitch_min` | −0.6981 | rad (−40°) | Follow camera |
| `follow_pitch_max` | 0.9599 | rad (55°) | Follow camera |
| `follow_pos_lag` | 0.08 | s | Follow camera |
| `follow_rot_lag` | 0.05 | s | Follow camera |
| `follow_fov` | 1.2217 | rad (70°; `Camera3D.fov` receives degrees) | Camera3D |
| `camera_collision_skin` | 0.08 | m | SpringArm3D margin |
| `camera_min_distance` | 0.6 | m | SpringArm3D |
| `camera_return_speed` | 8.0 | m/s | Follow camera |
| `MaxEnterSpeed` | 1.5 | m/s (Proposed) | Vehicle owns it. Gameplay reads it for the enter prompt |

No seated-camera row. Those numbers stay in the vehicle notes. `MaxEnterSpeed` is the one vehicle-owned row: `RequestEnter` is refused when vehicle speed is above it. The 1.5 m/s default is Proposed. `docs/vehicles/06` at `1dbecbc` still says the value is unset.

## 4. Acceptance

- Walk, run, stop, and a full reversal match at a 30 fps render and at a higher render rate. Metres per simulation second come from the physics tick, not from the frame delta.
- Walk 1.6 m/s and run 5.5 m/s (±5%) on flat ground.
- Jump works 0.12 s after walking off a ledge and when pressed 0.12 s before landing. No second jump in the air.
- The body walks a 45° (0.785 rad) slope and treats a 60° (1.047 rad) slope as a wall, given 50° (0.873 rad) max.
- The spring arm shortens on walls and eases out. It does not pass through the body (margin plus the ignore mask).
- After `HandOverInput` this arm is not current. After `ReleaseInput` it snaps to the body. On-foot load and teleport snap. A seated load does not.

## 5. InputMap

Defined in `game/project.godot`, owned by Gameplay, for Mac and Windows with the same action names.

On-foot and session, read by this module: `move_forward`, `move_back`, `move_left`, `move_right`, `sprint`, `jump`, `look_left`, `look_right`, `look_up`, `look_down`, mouse look, `interact`, `pause`, `exit_vehicle`.

Driving actions are in the same map and are not read by this script after `HandOverInput`: `throttle`, `brake`, `steer_left`, `steer_right`, `handbrake`, `horn`. `DowVehicle` reads those, plus seated look. `exit_vehicle` and `pause` stay here.

The open question that still blocks nothing in this table is Q4b in `architecture.md` §7. Dead zones are not specified by the Architect; use Godot’s default axis dead zone and record it in `game/config/player.json`. Another agent’s project settings arrive as GitHub issues labelled `project-setting`. Gameplay applies them in its next PR.
