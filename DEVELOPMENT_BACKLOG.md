# Development Backlog

This document is the working list of tasks for Dhaka Open World. It exists so milestone outcomes in [`PROJECT_ROADMAP.md`](PROJECT_ROADMAP.md) become items a single role can finish. Items below restate outcomes the vision already fixed. They are not scheduled, estimated, or assigned to a person. No engine-specific tasks belong here until an engine is accepted.

## How items are written

Each item should eventually name an owner role, a milestone, the paths it may touch, and a way to tell it is done. That format is not fixed yet.

### TODO

- [ ] Agree the item format and an id scheme.
- [ ] Link items to the role that owns the paths they change.
- [ ] Move finished items out of the open list and note them in [`CHANGELOG.md`](CHANGELOG.md).

## Milestone 1 — Research & Architecture

- [ ] Research notes for Mirpur 10, Mirpur 11, Pallabi, and Agargaon, with sources ready to register.
- [ ] Architecture boundaries for world data, the player, and one vehicle, written in `ARCHITECTURE.md`.
- [ ] ADR recording the engine decision, or an explicit continuation of “no engine yet” if research is still open.

### TODO

- [ ] Break the three outcomes above into reviewable changes.

## Milestone 2 — Playable Dhaka Prototype

- [ ] Real road geometry for Mirpur 10, Mirpur 11, Pallabi, and Agargaon in the playable world.
- [ ] Third-person player who can move through that geometry.
- [ ] One drivable vehicle on those roads.

### TODO

- [ ] Write acceptance checks for geometry, player, and vehicle.
- [ ] Split the work across Geo Researcher, World Generation Engineer, Vehicle & Traffic Engineer, and Gameplay Engineer without shared-path edits.

## Milestone 3 — Living City

- [ ] Traffic on the opening road network.
- [ ] Pedestrians in the opening area.
- [ ] Rickshaws and CNGs in the opening area.
- [ ] Vendors in the opening area.
- [ ] Area audio that belongs to those places.
- [ ] Day/night cycle.
- [ ] Weather.

### TODO

- [ ] Order these slices and name which slice depends on which data.
- [ ] Define a minimum density for the prototype streets.

## Milestone 4 — Gameplay Systems

- [ ] Interactions the player can perform in the opening area.
- [ ] Missions that use those interactions and the real places.
- [ ] Police response.
- [ ] Progression across play.
- [ ] Save and load of that state.

### TODO

- [ ] Write the first mission premise in `docs/story/` before gameplay implementation tasks are added.
- [ ] List the state save/load must keep.

## Milestone 5 — Visual Quality & Expansion

### TODO

- [ ] Add items only after Milestone 5’s visual bar and next geographic area are decided in the roadmap.

## Milestone 6 — Polish & Release

### TODO

- [ ] Add items only after the release checklist exists in the roadmap and an engine ADR identifies the build being polished.
