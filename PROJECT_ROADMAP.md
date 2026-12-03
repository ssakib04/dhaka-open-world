# Project Roadmap

This document is the ordered plan for Dhaka Open World, from research through a release candidate. It exists so agents sequence work the same way. Milestone order is the plan of record. Dates are not assigned. An engine is not selected here.

Each milestone lists the outcome already fixed by the project vision, then open questions the owning agents still have to answer.

## Milestone 1 — Research & Architecture

Establish the facts and the system boundaries the rest of the project depends on. Cover the real geography of Mirpur 10, Mirpur 11, Pallabi, and Agargaon; the provenance rules for every source; and an architecture that can express that geography without committing the repository to an engine.

### TODO

- [ ] Write exit criteria: which research notes, ADRs, and catalogue rules must exist before Milestone 2 starts.
- [ ] Name the geographic sources under consideration and record licence constraints before any geometry is imported.
- [ ] List the architecture questions that block world generation, the player, and the first vehicle.
- [ ] Record dependencies on Milestone 2 and what must stay unfinished on purpose.

## Milestone 2 — Playable Dhaka Prototype

Deliver a playable slice of Dhaka in Mirpur: real road geometry for the opening area, a third-person player, and one drivable vehicle. The area is Mirpur 10, Mirpur 11, Pallabi, and Agargaon, connected as one place the player can traverse.

### TODO

- [ ] Define “real road geometry” for this milestone: which feature classes (carriageways, junctions, footways) are in, and which are deferred.
- [ ] Define the playable acceptance check for the third-person player.
- [ ] Define the playable acceptance check for the one drivable vehicle.
- [ ] Define the minimum geographic extent that counts as the prototype.
- [ ] Record what this milestone does not include: traffic AI, missions, police, persistence.

## Milestone 3 — Living City

Make the prototype feel inhabited. Add traffic, pedestrians, rickshaws and CNGs, vendors, audio, a day/night cycle, and weather. Systems use the same road and place data as Milestone 2.

### TODO

- [ ] Split the living-city outcome into slices that can land separately: traffic, pedestrians, rickshaws/CNGs, vendors, audio, day/night, weather.
- [ ] Define density and behaviour targets for the opening area.
- [ ] Define which audio is environmental and which is vehicle or NPC-driven.
- [ ] Record dependencies on Milestone 2 geometry and on the asset register.

## Milestone 4 — Gameplay Systems

Add the systems that make the city a game: interactions, missions, police, progression, and save/load. Content stays original. Reference games inform quality of play and are not a source of plot, characters, or missions.

### TODO

- [ ] Define the interaction set required for the first missions.
- [ ] Define the first mission structure and how it uses Mirpur, Pallabi, and Agargaon.
- [ ] Define the police response model at a design level.
- [ ] Define progression: what changes across play, and what is persisted.
- [ ] Define save/load: what state must round-trip in the opening area.

## Milestone 5 — Visual Quality & Expansion

Raise the visual standard of the opening area and expand the playable city beyond the first four places. Direction, materials, and new geography are chosen in ADRs and research notes, not in this roadmap.

### TODO

- [ ] Define the visual-quality bar for the opening area.
- [ ] Choose the next geographic expansion and justify it with research.
- [ ] List art, world-generation, and performance work that expansion requires.
- [ ] Record licence and attribution impact of any new source data.

## Milestone 6 — Polish & Release

Stabilize the game for release: fix defects, hold performance, complete credits and licence obligations, and ship a build the team can stand behind.

### TODO

- [ ] Define the release platform and build type after the engine ADR.
- [ ] Define the polish checklist: known defects, performance, audio, save/load, credits.
- [ ] Define the attribution and licence review required before release.
- [ ] Define what “done” means for the opening city and for any expansion included in the release.

## TODO

- [ ] Add owners and dependency links from [`AGENT_RESPONSIBILITIES.md`](AGENT_RESPONSIBILITIES.md) once roles are staffed.
- [ ] Link each milestone to backlog items in [`DEVELOPMENT_BACKLOG.md`](DEVELOPMENT_BACKLOG.md) as those items are written.
- [ ] Revisit milestone boundaries when the engine ADR changes what a “playable build” is.
