# Gameplay

Notes on player interaction, police response, progression, and save/load live in this directory. The Gameplay Engineer owns it, and owns the Godot input map and character movement. Mission prose belongs in `docs/story/`.

Engine: Godot 4.7.x, Owner-approved pending spike S-0 (ADR-001 on `feature/architecture`). Owned code paths, not created by these notes: `game/project.godot`, `game/modules/gameplay/`, `extensions/gameplay/`, `libs/dow_save/`, `game/config/`.

Milestone 2 design docs:

- [architecture.md](architecture.md) — Godot mapping, the settled player/vehicle contract, and the one open question (Q4b)
- [controller-camera-spec.md](controller-camera-spec.md) — `CharacterBody3D`, follow `SpringArm3D`, and the 60 Hz physics tick
- [interaction-and-vehicle-flow.md](interaction-and-vehicle-flow.md) — `IVehicleEntry`, the agreed seat `Marker3D` rule, and Proposed `SeatDriver` / `MaxEnterSpeed`
- [milestone2-tasks.md](milestone2-tasks.md) — tasks, including M2-S0 and M2-PS (`project-setting` issues)
