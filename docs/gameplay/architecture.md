# Gameplay Framework Architecture

Godot 4.7.x design for Dhaka Open World, Milestone 2 and the systems that hang off it. Source: Chief Architect, `feature/architecture` at `57b2845` (PR #2). ADR-001 is Owner-approved and pending spike S-0. The exact 4.7.x patch is pinned at S-0. This note does not add `game/`, `extensions/`, or `libs/` files.

**Owned paths** (`docs/architecture/module-boundaries.md`): `game/project.godot`, `game/modules/gameplay/**`, `extensions/gameplay/**`, `libs/dow_save/**`, `game/config/**`, `docs/gameplay/**`. Gameplay owns the input map and character movement.

**Seated-control ruling.** Gameplay owns on-foot control, interaction, and vehicle entry/exit (`IInteractable` / `IVehicleEntry`). Once the player is seated, the Vehicle/Traffic Engineer owns the driving controller and the vehicle camera hooks. Input is handed over through `IVehicleEntry`. Method names are unchanged: `RequestEnter`, `RequestExit`, `HandOverInput`, `SuspendInput`, `ResumeInput`, `ReleaseInput`. The Milestone 2 sandbox actor is `DowSandboxVehicle`. See `interaction-and-vehicle-flow.md`.

## 1. Stack this module follows

| Rule | What Gameplay does |
|---|---|
| Engine | Godot 4.7.x. No project is created in this change. M2-0 waits until S-0 passes (ADR-001). |
| Languages | GDScript for glue, state, interaction, and the on-foot controller. C++20 in `libs/dow_save` with no engine headers and no `godot-cpp`. `extensions/gameplay` is a C++20 GDExtension only for the save bridge and for paths a profile shows are hot. |
| Units | Metres. Data and `libs/` use the local ENU frame: X=East, Y=North, Z=Up, float64 (ADR-007). Godot is Y-up, −Z forward, single precision. Conversion happens only in `DowCoord` (Architect, `libs/dow_core`). Gameplay does not convert in a second place. |
| Time | Fixed-timestep simulation (ADR-010). On-foot movement runs in the physics tick (`_physics_process`). The follow camera interpolates in render frames (`_process`). |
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
| Seated           DowSandboxVehicle after HandOverInput           |
|                  Driving controller and vehicle camera hooks     |
|                  are Vehicle's. Not in game/modules/gameplay.    |
+------------------------------------------------------------------+
| Engine-free      libs/dow_save (this module), libs/dow_core      |
|                  event bus + DowCoord (Architect)                |
+------------------------------------------------------------------+
```

Rules:

- While `OnFoot`, the current scene’s player is one `CharacterBody3D`. Gameplay does not take the vehicle as that body.
- While `InVehicle`, that body is parked and its physics tick is off. `DowSandboxVehicle` is the driven body. Vehicle owns its camera hooks. Gameplay’s `SpringArm3D` is released.
- Tick, after S-0 pins the physics rate:
  - `OnFoot`: read InputMap → autoload state → `CharacterBody3D` in `_physics_process` → interaction query on the physics space → UI. Follow camera interpolates in `_process`.
  - `InVehicle`: Gameplay does not integrate the vehicle and does not move the follow camera. It still reads `exit_vehicle` and `pause`. Driving actions and seated look are read by Vehicle after `HandOverInput`.

## 3. Module boundaries

| Module | Path | Owns | Does not own |
|---|---|---|---|
| Gameplay | paths in the header | InputMap, on-foot `CharacterBody3D`, follow `SpringArm3D`, interaction, entry/exit calls, session autoload, event-bus tags, save section | Driving controller, vehicle camera hooks, vehicle physics, `libs/dow_vehicle_api`, world streaming, `DowCoord` |
| Vehicle | `game/modules/vehicle`, `extensions/vehicle`, `libs/dow_vehicle_api` | `DowSandboxVehicle`, seats, exit geometry, and — after `HandOverInput` — the driving controller and vehicle camera hooks | On-foot movement, the InputMap resource, the follow camera, session state |
| Architect | `libs/dow_core` | `DowCoord`, the engine-free event-bus type, platform APIs | Gameplay policy |

`IVehicleEntry` signatures stay free of Godot types. `PlayerId` is a `DowId` (`uint64`), not a `Node`. The Godot scene for `DowSandboxVehicle` is Vehicle’s to add. Gameplay only calls the methods.

Shared save and events use the Architect’s names: `IDowSaveParticipant` (`libs/dow_save`, this module) and the tag bus (`Dow.<Module>.<Event>`), implemented in `libs/dow_core` and bridged to Godot signals from `game/modules/gameplay`.

## 4. Session

`GameState` is an autoload. It is the only object that changes the session state. Listeners use a `state_changed` signal. They do not assign the state.

| State | Who moves the player | Camera | Interaction |
|---|---|---|---|
| `Boot` | off | off | off |
| `MainMenu` | off | menu camera | off |
| `Loading` | off | held frame | off |
| `InGame` / `OnFoot` | `CharacterBody3D` physics tick | `SpringArm3D` in `_process` | on |
| `InGame` / `InVehicle` | `DowSandboxVehicle` | Vehicle camera hooks | off (`exit_vehicle` is an action, not a focus) |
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
- Load: `Loading` → apply sections → `InGame`. On foot, place the `CharacterBody3D` and snap the `SpringArm3D`. Seated: park the body, call `HandOverInput`, skip the enter animation, and let Vehicle snap its camera hooks.

### Events

Publish tags. Do not call Audio, Mission, or QA directly. The bus type is `libs/dow_core`; the signal bridge is gameplay glue.

## 6. File layout (not created by this note)

```
game/project.godot                          # InputMap, autoloads, window 1280×720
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

`DowSandboxVehicle` is not in this tree. Vehicle adds it under `game/modules/vehicle/`.

## 7. Open questions the Architect docs leave open

1. **S-0 outcome.** Exact Godot 4.7.x patch, and Forward+ or Mobile. M2-0 does not start until S-0 passes. If S-0 fails, ADR-001 is re-opened and this module does not pick a replacement. Jolt’s maturity is unverified for vehicles; the on-foot body does not grow a second motor because of that.
2. **Q4b.** macOS version and free disk on the 8 GB Mac are still unknown (`TECHNICAL_DECISIONS.md`).
3. **World anchor.** ADR-007 proposes the Mirpur 10 roundabout. The lat/lon is the Geo Researcher’s. `DowCoord` cannot be fixed until that anchor exists.
4. **Frame budget confirmation.** 30 fps at 1280×720 is the number these notes use. The facts table still marks that target PROPOSED for the Owner to confirm.
5. **Physics tick rate.** ADR-010 requires a fixed step and does not name hertz. This module uses Godot’s physics tick and does not choose a second rate.
6. **Parked body in the scene tree.** ADR docs do not say whether the seated `CharacterBody3D` is reparented to `Seat_Driver` or hidden in place. Vehicle still owns its transform between `HandOverInput` and `ReleaseInput`.

## 8. Conflicts with the Architect docs

Kept as written because the seated contract is already the one `docs/vehicles/06` implements. Not resolved here.

1. **Two vehicle APIs.** INTEGRATION_GUIDELINES §3.3 defines `IVehicle::request_enter`, `exit`, and `set_control(VehicleControl)` in `libs/dow_vehicle_api`. `VehicleControl` is throttle, brake, steer, handbrake, and gear. This module calls `IVehicleEntry` (`RequestEnter`, `RequestExit`, `HandOverInput`, `SuspendInput`, `ResumeInput`, `ReleaseInput`), hands seated look over with `HandOverInput`, and does not write that struct. NPC text in §3.4 says NPCs enter through `IVehicle::request_enter`, which is a different method. `docs/vehicles/06` at `83d8389` keeps the Gameplay names and does not rename them to the header.
2. **Node name.** The M2 test actor is `DowSandboxVehicle`. §3.3’s Godot adapter is a `DowVehicle` node. These notes do not merge the two names.
3. **Camera line.** ARCHITECTURE.md §5 lists camera under Gameplay with no seated split. These notes keep the follow `SpringArm3D` here and the vehicle camera hooks on Vehicle after `HandOverInput`.
4. **Event-bus path.** Module boundaries say Gameplay owns the bus. §3.6 puts the engine-free implementation in `libs/dow_core` (Architect). These notes own the tags and the signal bridge, and do not take `libs/dow_core`.
