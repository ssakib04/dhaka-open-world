# Gameplay Framework Architecture

Engine-agnostic design for Dhaka Open World, Milestone 2 and the later systems that hang off it. Owned paths: `Source/Player/`, `Source/Gameplay/`, `docs/gameplay/`. Engine, language, and low-level interfaces are owned by the Chief Architect; this document assumes those will be injected behind the contracts below.

File extensions and module-build files (`.Build.cs`, `CMakeLists`, `.asmdef`, etc.) are deferred until the engine is chosen. The tree is the intended layout once that happens.

## 1. Layers

```
+--------------------------------------------------------------+
| Presentation / UI   (prompts, pause, HUD; not owned here)    |
+--------------------------------------------------------------+
| Game State          GameStateMachine, session, pause, modes  |
+--------------------------------------------------------------+
| Gameplay systems    Interaction, Inventory, Progression,     |
|                     Combat, Save/Load (phased; see §4)       |
+--------------------------------------------------------------+
| Player / Camera     Controller, movement, camera modes,      |
|                     possession / input routing               |
+--------------------------------------------------------------+
| Engine services (Architect)  input, physics, animation,      |
|                              collision, time, serialization  |
+--------------------------------------------------------------+
```

Rules:

- Gameplay never talks to a raw engine API. It goes through Architect-owned interfaces (`IInput`, `ICharacterMotor`, `IAnimation`, `IPhysicsQuery`, `ITime`, `ISerializer`).
- Player code may possess at most one pawn at a time (on-foot character **or** a vehicle the Vehicle engineer owns).
- Tick order, once the engine is chosen: Input → GameState → Controller / Vehicle (exclusive) → Camera → Interaction query → UI.

## 2. Module boundaries

| Module | Path | Owns | Does not own |
|---|---|---|---|
| Player | `Source/Player/` | On-foot controller, camera rig and mode switch, possession of the player pawn, input routing while on foot, enter/exit *requests* | Vehicle simulation, seat sockets, vehicle physics, world streaming |
| Gameplay | `Source/Gameplay/` | Game state machine, interaction framework, later inventory / progression / combat / save-load | Character movement implementation, rendering, UI widgets, persistence format |
| Docs | `docs/gameplay/` | Specs and contracts for the two modules above | Engine architecture docs |
| Vehicle (other owner) | (TBD by Vehicle / Architect) | Vehicle physics, seats, enter/exit animation anchors, exit-point geometry, driving input while possessed | Player camera, on-foot movement, game state |
| Engine / Architect | (TBD) | Input map, character motor, physics queries, animation graph hook, time, serialization backend | Gameplay policy (when you can interact, what a save contains) |

Shared types live in a thin contract surface (proposed `Source/Gameplay/Contracts/` or an Architect-provided `Source/Shared/`). Player and Vehicle both depend on contracts; they do not depend on each other.

## 3. Game state management

`GameStateMachine` is the only object allowed to change the high-level session state. Systems subscribe; they do not set the state themselves.

| State | Player controller | Camera | Interaction | Notes |
|---|---|---|---|---|
| `Boot` | off | off | off | Engine / subsystem init |
| `MainMenu` | off | menu / idle | off | No world simulation required |
| `Loading` | off | loading cam or last frame | off | Streaming / save apply |
| `InGame` | on-foot or vehicle (see mode) | follow or vehicle cam | on | Default play |
| `Paused` | frozen | frozen | off | Time scale 0; input only for pause UI |
| `Cutscene` | disabled or scripted | cinematic | off | Possession retained; input swallowed |

`InGame` has a sub-mode, not a separate top-level state:

- `OnFoot` — Player owns the character motor and follow camera.
- `InVehicle` — Vehicle owns the driven pawn and driving input; Player keeps the camera but switches it to vehicle mode; the on-foot pawn is parked (hidden / attached; see vehicle contract).

Transitions that must be explicit and rejected if preconditions fail:

- `MainMenu` → `Loading` → `InGame` (new game or load)
- `InGame` ↔ `Paused`
- `InGame` ↔ `Cutscene`
- `InGame` → `Loading` → `MainMenu` (quit to menu)
- `OnFoot` ↔ `InVehicle` (only via the enter/exit handshake)

Pause does not drop vehicle possession. Loading is the only state that may mutate save-backed data in bulk.

Session object (`GameSession`) holds: current state, current sub-mode, active save slot id, player pawn id, possessed vehicle id (or none), and a monotonic gameplay time that does **not** advance in `Paused` or `Loading`.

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
- M2 needs only the service shell and an empty flag set (e.g. `CanDrive`, `CanSprint`) so the controller can query it later.

### Combat

- Lives in `Source/Gameplay/Combat/` later. Depends on `ICharacterMotor`, `IAnimation`, and a hit-query interface.
- The controller exposes a *busy* / *action* state (locomotion, airborne, interacting, driving, in-combat) that combat and interaction both respect. Driving and interacting cancel or block combat and vice versa.
- M2 ships the action-state enum and the block rules only.

### Save / load

- `ISaveGame` payload is a versioned blob assembled by Gameplay: session meta, player transform and possession, inventory, progression, and a Vehicle-provided sub-blob (vehicle transforms, damage). World/streaming save is Architect-owned and composed in at the same slot.
- `SaveService` writes only from `InGame` or `Paused`, never mid-enter/exit or mid-Loading.
- Load always goes `→ Loading →` apply snapshot → possess the correct pawn → camera snap (no blend) → `InGame`.
- M2: define the payload shape and a no-op `ISerializer` adapter. Do not implement slot UI.

## 5. Proposed file structure

```
Source/Player/
  PlayerController      # possession, input routing, enter/exit requests
  CharacterMovement     # walk/run/jump policy on top of ICharacterMotor
  PlayerCamera          # mode machine + follow / vehicle rigs
  CameraCollision
  PlayerInputMap        # action names; binding tables come from Architect
  PlayerActionState     # locomotion / airborne / interacting / driving

Source/Gameplay/
  Contracts/            # IInteractable, IVehicleEntry, IInventory, ISaveGame, ...
  GameStateMachine
  GameSession
  Interaction/          # query, focus, prompt, start/cancel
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

## 6. Open questions for the Chief Architect

1. **Engine and language.** Unreal, Unity, Godot, or custom? This decides units (cm vs m), module files, and pawn/possession vocabulary.
2. **Input system.** Who owns the action map and device routing? Does Gameplay only bind to named actions (`Move`, `Sprint`, `Jump`, `Interact`, `Pause`), or do we register our own contexts?
3. **Physics / character movement ownership.** Does Architect ship a full character motor (capsule, grounding, slopes, steps) that Player only parametrizes, or does Player implement movement on a generic rigid body / character controller?
4. **Units, up-axis, and handedness.** Defaults in the controller spec assume 1 unit = 1 meter and Y-up or Z-up to be confirmed.
5. **Tick and time.** Fixed vs variable step; who pauses `ITime`; authority for interpolation.
6. **Animation interface.** How does Player request locomo graphs, jump starts, and enter/exit vehicle anims? Who owns root motion?
7. **Shared contract location.** `Source/Gameplay/Contracts/` vs a top-level `Source/Shared/` module.
8. **Serialization backend and save slot path.** What does `ISerializer` wrap (JSON, binary, engine save-game)?
9. **Single-player vs net.** M2 assumes single-player offline. If that is wrong, possession and save need a different ownership model.
10. **Branch / module bootstrap.** `feature/gameplay` does not exist yet; `Source/` and `docs/` are absent on `main`. Confirm layout before any commit (commits wait for GTA-1 “repo ready”).
