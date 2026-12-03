# Gameplay Framework Architecture

Engine-agnostic design for Dhaka Open World, Milestone 2 and the later systems that hang off it. Owned paths: `Source/Player/`, `Source/Gameplay/`, `docs/gameplay/`. No engine is selected ([ADR-0002](../../TECHNICAL_DECISIONS.md)). Engine, language, and low-level interfaces stay with the Chief Architect; this document assumes those will be injected behind the contracts below. These notes do not add project files.

**Seated-control ruling.** Gameplay owns on-foot control, interaction, and vehicle entry/exit (`IInteractable` / `IVehicleEntry`). Once the player is seated, the Vehicle/Traffic Engineer owns the driving controller and the vehicle camera hooks. Input for those is handed over through `IVehicleEntry`. See `interaction-and-vehicle-flow.md`.

File extensions and module-build files are deferred until an engine ADR exists. The tree in §5 is the intended layout after that, not a tree to create now.

## 1. Layers

```
+--------------------------------------------------------------+
| Presentation / UI   (prompts, pause, HUD; not owned here)    |
+--------------------------------------------------------------+
| Game State          GameStateMachine, session, pause, modes  |
+--------------------------------------------------------------+
| Gameplay systems    Interaction, entry/exit, Inventory,      |
|                     Progression, Combat, Save/Load (see §4)  |
+--------------------------------------------------------------+
| On foot             Controller, follow camera, enter/exit    |
|                     requests. Not the driving controller.    |
+--------------------------------------------------------------+
| Seated (Vehicle)    Driving controller and vehicle camera    |
|                     hooks, after IVehicleEntry hands input   |
|                     over. Not owned by Gameplay.             |
+--------------------------------------------------------------+
| Engine services (Architect)  input device, physics,          |
|                              animation, collision, time,     |
|                              serialization                   |
+--------------------------------------------------------------+
```

Rules:

- Gameplay never talks to a raw engine API. It goes through Architect-owned interfaces (`IInput`, `ICharacterMotor`, `IAnimation`, `IPhysicsQuery`, `ITime`, `ISerializer`).
- While `OnFoot`, Player possesses the on-foot character and no other pawn. While seated, Player possesses nothing: the on-foot pawn is parked, and Vehicle’s driving controller is the active control. Gameplay never possesses the vehicle.
- Tick order, once an engine exists:
  - `OnFoot`: Input → GameState → on-foot controller → follow camera → interaction query → UI.
  - `InVehicle`: Input → GameState → Vehicle driving controller and vehicle camera hooks (Gameplay does not tick either) → UI. The interaction query does not run; exit is an entry action, not a focus target.

## 2. Module boundaries

| Module | Path | Owns | Does not own |
|---|---|---|---|
| Player | `Source/Player/` | On-foot controller, follow camera and its collision, possession of the on-foot pawn, on-foot input, enter/exit requests, `HandOverInput` / `ReleaseInput` calls | Driving controller, vehicle camera, vehicle simulation, seat sockets, world streaming |
| Gameplay | `Source/Gameplay/` | Game state machine, interaction framework (`IInteractable`), entry/exit orchestration (`IVehicleEntry`), later inventory / progression / combat / save-load | Character movement implementation, driving controller, vehicle camera, rendering, UI widgets, persistence format |
| Docs | `docs/gameplay/` | Specs and contracts for the modules above | Engine architecture docs, vehicle physics notes |
| Vehicle (other owner) | (TBD by Vehicle / Architect, after an engine ADR) | Vehicle physics, seats, enter/exit animation anchors, exit-point geometry; once the player is seated, the driving controller and the vehicle camera hooks. Receives driving input through `IVehicleEntry` | On-foot movement, follow camera, interaction policy, game state |
| Engine / Architect | (TBD) | Input device map, character motor, physics queries, animation graph hook, time, serialization backend | Gameplay policy (when you can interact, what a save contains) and driving policy |

Shared types live in a thin contract surface (proposed `Source/Gameplay/Contracts/` or an Architect-provided `Source/Shared/`). Player and Vehicle both depend on contracts; they do not depend on each other. `IVehicleEntry` is that shared entry surface. Vehicle’s internal control struct is not part of this contract; Gameplay does not write it.

## 3. Game state management

`GameStateMachine` is the only object allowed to change the high-level session state. Systems subscribe; they do not set the state themselves.

| State | Who controls the player | Camera | Interaction | Notes |
|---|---|---|---|---|
| `Boot` | off | off | off | Engine / subsystem init |
| `MainMenu` | off | menu / idle | off | No world simulation required |
| `Loading` | off | loading view or last frame | off | Streaming / save apply |
| `InGame` / `OnFoot` | Player on-foot controller | Player follow camera | on | Default play |
| `InGame` / `InVehicle` | Vehicle driving controller | Vehicle camera hooks | off (exit is an entry action) | Input already handed over |
| `Paused` | frozen | frozen (follow rig, or Vehicle hooks while seated) | off | Time scale 0; input only for pause UI |
| `Cutscene` | disabled or scripted | cinematic | off | Seated handoff is suspended, not dropped |

`InGame` has a sub-mode, not a separate top-level state:

- `OnFoot` — Player owns the character motor and the follow camera.
- `InVehicle` — the player is seated. Vehicle owns the driving controller and the vehicle camera hooks. Player does not keep a vehicle camera mode. The on-foot pawn is parked (hidden or attached; see the entry contract).

Transitions that must be explicit and rejected if preconditions fail:

- `MainMenu` → `Loading` → `InGame` (new game or load)
- `InGame` ↔ `Paused`
- `InGame` ↔ `Cutscene`
- `InGame` → `Loading` → `MainMenu` (quit to menu)
- `OnFoot` ↔ `InVehicle` (only via the enter/exit handshake, including `HandOverInput` / `ReleaseInput`)

Pause does not drop a seated handoff. While seated, pause calls `SuspendInput` on `IVehicleEntry` and unpause calls `ResumeInput`. Loading is the only state that may mutate save-backed data in bulk.

Session object (`GameSession`) holds: current state, current sub-mode, active save slot id, player pawn id, seated vehicle id (or none), and a monotonic gameplay time that does **not** advance in `Paused` or `Loading`.

## 4. Later systems (architecture only for M2)

These are designed now so M2 interfaces do not have to be torn up. They are not M2 implementation work except for the reserved hooks.

### Inventory

- `InventoryComponent` on the player (or a player-profile object that survives pawn swaps).
- Items are data: `ItemId`, stack count, metadata. Definitions come from a data table / asset the content team owns.
- Capacity and filters are policy in Gameplay, not in UI.
- Hook: interaction “take” and vehicle “stash” both call `IInventory.TryAdd` / `TryRemove`. Vehicle storage, if any, is a separate inventory instance the Vehicle engineer exposes.

### Progression

- `ProgressionService`: player level / unlock flags / stat modifiers.
- Read-only from combat, inventory, and mission code. Writes go through `ApplyReward` / `Unlock` so save and UI can listen to one event stream.
- M2 needs only the service shell and an empty flag set (e.g. `CanDrive`, `CanSprint`) so the on-foot controller and the entry check can query it later.

### Combat

- Lives in `Source/Gameplay/Combat/` later. Depends on `ICharacterMotor`, `IAnimation`, and a hit-query interface.
- The on-foot controller exposes a *busy* / *action* state (locomotion, airborne, interacting, seated, in-combat) that combat and interaction both respect. Being seated and interacting cancel or block combat and vice versa. The driving controller itself stays with Vehicle.
- M2 ships the action-state enum and the block rules only.

### Save / load

- `ISaveGame` payload is a versioned blob assembled by Gameplay: session meta, player transform and seated vehicle id, inventory, progression, and a Vehicle-provided sub-blob (vehicle transforms, damage). World/streaming save is Architect-owned and composed in at the same slot.
- `SaveService` writes only from `InGame` or `Paused`, never mid-enter/exit or mid-Loading.
- Load always goes `→ Loading →` apply snapshot → restore the correct sub-mode → `InGame`.
  - On foot: possess the on-foot pawn and snap the follow camera (no blend).
  - Seated: park the pawn, call `HandOverInput`, and let Vehicle acquire its camera hooks with no blend. Skip the enter animation.
- M2: define the payload shape and a no-op `ISerializer` adapter. Do not implement slot UI.

## 5. Proposed file structure

Deferred until an engine ADR allows project files. Not created by this design note.

```
Source/Player/
  PlayerController      # on-foot possession, on-foot input, enter/exit requests
  CharacterMovement     # walk/run/jump policy on top of ICharacterMotor
  PlayerCamera          # on-foot follow rig only
  CameraCollision       # follow-rig probe only
  PlayerInputMap        # on-foot action names; binding tables come from Architect
  PlayerActionState     # locomotion / airborne / interacting / seated

Source/Gameplay/
  Contracts/            # IInteractable, IVehicleEntry, IInventory, ISaveGame, ...
  GameStateMachine
  GameSession
  Interaction/          # query, focus, prompt, start/cancel, entry/exit
  Inventory/            # reserved; stub types in M2
  Progression/          # reserved; stub types in M2
  Combat/               # reserved; action-state rules only in M2
  Save/                 # payload + SaveService; serializer adapter

docs/gameplay/
  architecture.md
  controller-camera-spec.md
  interaction-and-vehicle-flow.md
  milestone2-tasks.md
```

The driving controller and the vehicle camera hooks are not in this tree. They belong to the Vehicle engineer and appear only after `HandOverInput`.

## 6. Open questions for the Chief Architect

1. **Engine and language.** Still open under ADR-0002. Unity, Unreal, Godot, or custom? This decides units (cm vs m), module files, and pawn vocabulary. This document does not pick one.
2. **Input split.** Gameplay binds on-foot and session actions (`Move`, `Sprint`, `Jump`, `Look` while on foot, `Interact`, `Pause`, `ExitVehicle`). After `HandOverInput`, driving input and seated look are Vehicle’s. Can the shared action map split those contexts without Gameplay reading the driving devices?
3. **Physics / character movement ownership.** Does Architect ship a full character motor (capsule, grounding, slopes, steps) that Player only parametrizes, or does Player implement movement on a generic rigid body / character controller?
4. **Units, up-axis, and handedness.** Defaults in the controller spec assume 1 unit = 1 meter. Up axis and handedness are unconfirmed.
5. **Tick and time.** Fixed vs variable step; who pauses `ITime`; authority for interpolation. While seated, pause must also suspend Vehicle through `IVehicleEntry`.
6. **Animation interface.** How does Player request locomotion graphs, jump starts, and enter/exit anims? Who owns root motion?
7. **Shared contract location.** `Source/Gameplay/Contracts/` vs a top-level `Source/Shared/` module. `IVehicleEntry` has two implementors’ owners and should not live inside Vehicle’s private code.
8. **Serialization backend and save slot path.** What does `ISerializer` wrap (JSON, binary, engine save-game)?
9. **Single-player vs net.** M2 assumes single-player offline. If that is wrong, the seated handoff and save need a different ownership model.
10. **Project files.** ADR-0002 forbids engine project files until a later ADR. Do not treat §5 as permission to add `Source/`.
