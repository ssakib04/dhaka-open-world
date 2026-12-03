# Architecture

This document describes how Dhaka Open World is divided into systems and how those systems exchange data. It exists so every agent builds against the same boundaries. It does not select a game engine, a language, or a runtime. Those choices are architecture decision records in [`TECHNICAL_DECISIONS.md`](TECHNICAL_DECISIONS.md), and none has been accepted yet.

The opening playable area is Mirpur 10, Mirpur 11, Pallabi, and Agargaon. Architecture has to support real road geometry, a third-person player, and one drivable vehicle before it takes on city simulation or mission systems.

## TODO

### Engine and runtime

- [ ] Record candidate engines and the criteria used to compare them.
- [ ] Accept one engine in an ADR before any engine project files are committed.
- [ ] Name the language, build entry, and dependency policy that follow from that ADR.

### World representation

- [ ] Define how real road geometry is stored, identified, and versioned.
- [ ] Define the coordinate reference used for Dhaka and how it is documented.
- [ ] Define the unit of streaming or loading for the four-area opening district.
- [ ] Define how catalogue data in `data/catalogue/` becomes a runtime world through `tools/worldgen/`.

### Playable prototype boundaries

- [ ] Specify the third-person player: movement, camera, and collision against real roads and blockages.
- [ ] Specify the single drivable vehicle: seating, controls, and what “drivable on real roads” means for Milestone 2.
- [ ] List systems that are explicitly out of the prototype (traffic, missions, police, save/load) so they are not smuggled in early.

### Living city and gameplay

- [ ] Sketch the simulation boundary between vehicles, pedestrians, rickshaws, CNGs, and vendors.
- [ ] Sketch where interactions, missions, police response, progression, and save/load sit relative to the world model.
- [ ] Sketch day/night and weather as data that other systems read, once those systems exist.

### Cross-cutting

- [ ] Define how a save file refers to world version and content version.
- [ ] Define performance budgets only after a playable prototype can be measured.
- [ ] Keep this document aligned with accepted ADRs. A contradiction is resolved by updating one of them in the same change.
