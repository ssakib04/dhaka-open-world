# Gameplay Framework Architecture

Godot 4.7.x design for Dhaka Open World, Milestone 2 and the systems that hang off it. ADR-001 is Owner-approved and pending spike S-0. S-0 pins the latest 4.7.x stable available at spike time. The renderer (Forward+ or Mobile) is whichever meets S-0 criterion C2. Until that result is recorded, this module uses only features both renderers support. This note does not add `game/`, `extensions/`, or `libs/` files.

**Owned paths** (`docs/architecture/module-boundaries.md`): `game/project.godot`, `game/modules/gameplay/**`, `extensions/gameplay/**`, `libs/dow_save/**`, `game/config/**`, `docs/gameplay/**`. Gameplay owns the InputMap and on-foot character movement.

**Settled seated rule.** Gameplay owns the InputMap, on-foot control, the follow camera, interaction, and entry/exit (`IInteractable` / `IVehicleEntry`). After `HandOverInput` and until `ReleaseInput`, Vehicle owns the driving controller and the vehicle camera hooks. While seated, the vehicle’s `Camera3D` is current and the follow camera is inactive. Gameplay still reads `exit_vehicle` and `pause`. Method names: `RequestEnter`, `RequestExit`, `HandOverInput`, `SuspendInput`, `ResumeInput`, `ReleaseInput`. `DowVehicle` is the production Vehicle-owned node. `DowSandboxVehicle` is the Milestone 2 placeholder scene that instances it. Gameplay calls `IVehicleEntry` only. See `interaction-and-vehicle-flow.md`.

## 1. Stack this module follows

| Rule | What Gameplay does |
|---|---|
| Engine | Godot 4.7.x. No project is created in this change. M2-0 waits until S-0 passes (ADR-001). |
| Languages | GDScript for glue, state, interaction, and the on-foot controller. C++20 in `libs/dow_save` with no engine headers and no `godot-cpp`. `extensions/gameplay` is a C++20 GDExtension only for the save bridge and for paths a profile shows are hot. |
| Units | Metres. Contract positions are ENU float64: East, North, Up. `DowCoord` (Architect, `libs/dow_core`) maps (E, N, U) to Godot (x=E, y=U, z=−N). Gameplay does not convert in a second place. The origin is not hardcoded: local metres are EPSG:32646 minus an integer origin from the world manifest. World Generation proposes (232043, 2635564), about lon/lat (90.37, 23.809), pending Geo Researcher confirmation. |
| Time | Physics tick 60 Hz, `max_physics_steps_per_frame` 4, set by Gameplay in `project.godot` (Proposed; S-0 verifies). On-foot movement runs in `_physics_process`. The follow camera interpolates in `_process`. Engine-free AI logic runs at a fixed 20 Hz with interpolation. This module does not step that clock. |
| Portability | No platform-specific APIs. Those belong only in `libs/dow_core/platform/` (Architect). Paths are `res://` and `user://`. The demo is Mac and Windows. Windows is not measured on this machine (ADR-010). |
| Budget | The only machine is a MacBook Air M2 with 8 GB unified RAM. Design target: 30 fps at 1280×720 internal, upscaled, heat-soaked; game process ≤ 3 GB; editor scene ≤ 3 GB (INTEGRATION_GUIDELINES §7). Everything free (ADR-009): Godot is MIT; no paid tools, assets, or LFS use from this module. |
| Input and movement | Gameplay owns both. The InputMap lives in `game/project.godot`. On-foot motion is a `CharacterBody3D` in `game/modules/gameplay`. |

`extensions/gameplay` is not where the state machine, prompts, or walk policy go. Those are GDScript.

## 2. Layers

```
+------------------------------------------------------------------+
| UI glue          Control / CanvasLayer prompts and pause         |
|                  (GDScript, game/modules/gameplay)                |
+------------------------------------------------------------------+
| Session          Autoload GameState + GameSession, signals       |
+------------------------------------------------------------------+
| Interaction      IInteractable query, IVehicleEntry calls        |
+------------------------------------------------------------------+
| On foot          CharacterBody3D in _physics_process             |
|                  SpringArm3D follow camera in _process           |
+------------------------------------------------------------------+
| Seated           DowVehicle after HandOverInput. Its Camera3D    |
|                  is current. Follow camera inactive. Driving     |
|                  controller is Vehicle's.                        |
+------------------------------------------------------------------+
| Engine-free      libs/dow_save (this module), libs/dow_core      |
|                  event bus + DowCoord (Architect)                |
+------------------------------------------------------------------+
```

Rules:

- While `OnFoot`, the current scene’s player is one `CharacterBody3D`. Gameplay does not take the vehicle as that body.
- While `InVehicle`, Gameplay has disabled that body (collision, physics, and processing off) and reparented the player’s visual node under the seat `Marker3D` Vehicle exposes. `DowVehicle` is the driven body. Its `Camera3D` is current. The follow camera is inactive.
- Tick:
  - `OnFoot`: read InputMap → autoload state → `CharacterBody3D` in the 60 Hz physics tick → interaction query → UI. Follow camera interpolates in `_process`.
  - `InVehicle`: Gameplay does not integrate the vehicle and does not update the follow camera. It still reads `exit_vehicle` and `pause`. Driving actions and seated look are read by Vehicle after `HandOverInput`.

## 3. Module boundaries

| Module | Path | Owns | Does not own |
|---|---|---|---|
| Gameplay | paths in the header | InputMap, on-foot `CharacterBody3D`, follow `SpringArm3D`, interaction, `IVehicleEntry` calls, session autoload, `Dow.Gameplay.*` tags, the Godot signal bridge, save section, `project.godot` physics keys above | Driving controller, vehicle camera, vehicle physics, `libs/dow_vehicle_api`, the engine-free event bus, `DowCoord` |
| Vehicle | `game/modules/vehicle`, `extensions/vehicle`, `libs/dow_vehicle_api` | Production node `DowVehicle`. M2 scene `DowSandboxVehicle` instances it. Seat `Marker3D`. After `HandOverInput`, the driving controller and the vehicle `Camera3D`. `IVehicle::set_control` is the AI/traffic path only | On-foot movement, the InputMap, the follow camera, player enter/exit |
| Architect | `libs/dow_core` | Engine-free event bus, tag registry, `DowCoord`, platform APIs | Gameplay policy, `Dow.Gameplay.*` tag strings |

`IVehicleEntry` is the settled player-to-vehicle contract. `request_enter` and `exit` are being removed from `IVehicle`. Gameplay does not call `set_control`. Signatures stay free of Godot types. `PlayerId` is a `DowId` (`uint64`), not a `Node`.

The engine-free bus and the tag registry live in `libs/dow_core`. Gameplay owns only the Godot signal bridge and tags under `Dow.Gameplay.*`. Each module owns its own prefix. A new cross-module tag is a GitHub issue labelled `contract-request`, assigned to the Architect. Another agent’s `project.godot` keys arrive as issues labelled `project-setting`. Gameplay applies those keys in its next PR and does not edit their branch to do it.

## 4. Session

`GameState` is an autoload. It is the only object that changes the session state. Listeners use a `state_changed` signal. They do not assign the state.

| State | Who moves the player | Camera | Interaction |
|---|---|---|---|
| `Boot` | off | off | off |
| `MainMenu` | off | menu camera | off |
| `Loading` | off | held frame | off |
| `InGame` / `OnFoot` | `CharacterBody3D` physics tick | `SpringArm3D` in `_process` | on |
| `InGame` / `InVehicle` | `DowVehicle` | Vehicle `Camera3D` current; follow camera inactive | off (`exit_vehicle` is still read) |
| `Paused` | physics tick paused | follow rig frozen, or Vehicle hooks held via `SuspendInput` | off |
| `Cutscene` | scripted or off | cinematic `Camera3D` | off |

`SceneTree.paused` stops `_physics_process`. While seated, pause also calls `SuspendInput`. Unpause calls `ResumeInput`. Pause does not clear the seat.

`GameSession` (autoload) holds: state, sub-mode, save slot id, player `DowId`, seated vehicle `DowId` or none, and play time that does not advance in `Paused` or `Loading`.

Transitions that must be rejected when the precondition fails:

- `MainMenu` → `Loading` → `InGame`
- `InGame` ↔ `Paused`
- `InGame` ↔ `Cutscene`
- `InGame` → `Loading` → `MainMenu`
- `OnFoot` ↔ `InVehicle` only through `IVehicleEntry`, including `HandOverInput` / `ReleaseInput`

## 5. Later systems

Designed so the M2 surface does not have to be replaced. Not M2 work except the stubs in `milestone2-tasks.md`.

### Inventory and progression

- Inventory data sits on the player profile, not on a node that is freed when the body is parked. Items are `DowId` plus stack count.
- `CanSprint` and `CanDrive` are flags the on-foot controller and `CanEnter` read. M2 stubs them true.
- Combat is later. The action state (`Locomotion`, `Airborne`, `Interacting`, `Seated`) is what combat will have to respect. The driving controller stays with Vehicle.

### Save / load

- Owner: `libs/dow_save`. On-disk format is the Architect’s `SaveSlot` JSON (INTEGRATION_GUIDELINES §3.5): header plus ordered sections. Positions in the payload are ENU float64. No `Node` pointers, no absolute paths, no Godot `Resource` as the file.
- A GDScript `Resource` may mirror a slot in memory for the autoload. `extensions/gameplay` is the bridge that calls the C++ lib. The bridge is not a second serializer.
- Gameplay’s section records the player pose and the seated vehicle id. Vehicle, NPC, and Mission own their own sections and implement `IDowSaveParticipant`.
- Writes happen in `InGame` or `Paused`, never mid-enter or mid-`Loading`.
- Load: `Loading` → apply sections → `InGame`. On foot, place the `CharacterBody3D` and snap the `SpringArm3D`. Seated: disable the body, reparent the visual under the seat `Marker3D`, call `HandOverInput`, skip the enter animation, and make the vehicle `Camera3D` current.

### Events

Do not call Audio, Mission, or QA directly. Publish `Dow.Gameplay.*` through the signal bridge. The bus itself is `libs/dow_core`. Gameplay does not add another module’s prefix.

## 6. File layout (not created by this note)

```
game/project.godot                          # InputMap, 60 Hz, max_physics_steps_per_frame 4, 1280×720
game/config/player.json                     # on-foot tunables, SI units
game/modules/gameplay/player/player.tscn    # CharacterBody3D + SpringArm3D + Camera3D
game/modules/gameplay/player/player_body.gd # movement policy, _physics_process
game/modules/gameplay/player/follow_camera.gd
game/modules/gameplay/session/game_state.gd # autoload
game/modules/gameplay/interaction/          # query, IVehicleEntry calls
game/modules/gameplay/save/save_service.gd
extensions/gameplay/                        # GDExtension: dow_save bridge, hot paths only
libs/dow_save/                              # C++20, CMake, no godot-cpp
docs/gameplay/
```

`DowVehicle` and `DowSandboxVehicle` are not in this tree. Vehicle adds them under `game/modules/vehicle/`.

## 7. Open question

**Q4b.** macOS version and free disk on the 8 GB Mac are still unknown (`TECHNICAL_DECISIONS.md` on `feature/architecture` at `57b2845`).

The 30 fps at 1280×720 figure is the design budget these notes use. That same facts table still marks the target PROPOSED for the Owner to confirm.

## 8. Settled with the Architect

These are the rulings. They are not open.

1. **`IVehicleEntry` is the player-to-vehicle contract.** `IVehicle::set_control` is only the AI/traffic path. `request_enter` and `exit` are being removed from `IVehicle`. Gameplay does not call them.
2. **`DowVehicle` is the production node Vehicle owns.** `DowSandboxVehicle` is the Milestone 2 placeholder scene that instances it. Gameplay calls `IVehicleEntry` only.
3. **Seated camera and input.** After `HandOverInput` and until `ReleaseInput`, Vehicle owns the driving controller and the vehicle camera hooks. The vehicle `Camera3D` is current. The follow camera is inactive. Gameplay still reads `exit_vehicle` and `pause`.
4. **Event bus.** The engine-free bus and the tag registry are in `libs/dow_core` (Architect). Gameplay owns the Godot signal bridge and `Dow.Gameplay.*` only.
5. **Physics step.** 60 Hz and `max_physics_steps_per_frame` 4 in `project.godot` (Proposed; S-0 verifies). Engine-free AI is 20 Hz with interpolation, not this tick.
6. **Origin.** Not a constant in gameplay code. EPSG:32646 minus the manifest’s integer origin. `DowCoord` maps (E, N, U) to (x=E, y=U, z=−N).
7. **Parked body.** Agreed with Vehicle (`docs/vehicles/06` at `1dbecbc`). Vehicle exposes a seat `Marker3D` and never writes the player node. On `HandOverInput`, Gameplay disables the `CharacterBody3D` (collision, physics, and processing off) and reparents the visual under that marker. `RequestExit` returns `ExitGrant.worldPose` (driver-side door first, clearance-checked, then the other sides). `ReleaseInput` only hands input back. Gameplay then reparents the visual and places the player at that pose. The marker name `SeatDriver` is Proposed, pending Architect and Vehicle agreement.

`feature/architecture` at `57b2845` has not yet been edited to this ruling. INTEGRATION_GUIDELINES §3.3 there still shows `request_enter` / `exit` on `IVehicle`, and ADR-007 there still names a Mirpur 10 roundabout anchor. This note follows the ruling above.
