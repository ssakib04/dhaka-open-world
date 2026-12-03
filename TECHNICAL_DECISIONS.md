# Technical Decisions

This document is the architecture decision record (ADR) log for Dhaka Open World. It exists so a technical choice has a status, a date, and consequences, and so later work can follow the accepted choice instead of a chat message. The log below records only constraints fixed at bootstrap. Comparative engine decisions are intentionally absent.

## Record format

Copy this block for the next id. Keep ids stable. Do not renumber an accepted record. Supersede it with a newer ADR instead.

```markdown
### ADR-NNNN: Title

- Status: Proposed | Accepted | Superseded by ADR-NNNN
- Date: YYYY-MM-DD

**Context**

What forced the decision.

**Decision**

The choice, in one or two sentences.

**Consequences**

What agents must do, and what they must not introduce, because of this choice.
```

## Log

### ADR-0001: Repository is the single source of truth

- Status: Accepted
- Date: 2026-12-03

**Context**

Several roles will research Dhaka, design systems, and propose assets at the same time. Notes that live outside the repository drift.

**Decision**

This repository is the single source of truth for vision, architecture, geography, backlog, technical decisions, and asset provenance. A claim that is not recorded here is not a project decision.

**Consequences**

Agents land their work in the owned paths listed in [`AGENT_RESPONSIBILITIES.md`](AGENT_RESPONSIBILITIES.md). External drafts become real only when a pull request merges them.

### ADR-0002: No game engine is selected

- Status: Accepted
- Date: 2026-12-03

**Context**

The repository is being bootstrapped so roles can work in parallel. Choosing an engine before architecture and geographic constraints are written would scatter project files through the tree and bias later research.

**Decision**

No game engine is selected. Engine project files, engine metadata, and engine-specific source stay out of the repository until a later ADR accepts an engine.

**Consequences**

Tools under `tools/worldgen/` and notes under `docs/` stay engine-neutral. A pull request that adds an engine project is incomplete without a superseding or follow-on ADR that names the engine.

### ADR-0003: Reference games set a quality bar only

- Status: Accepted
- Date: 2026-12-03

**Context**

The game is original and aims at the quality and systemic play of contemporary open-world action games. Grand Theft Auto VI is the named reference for that bar.

**Decision**

Grand Theft Auto VI is a quality and gameplay reference only. Story, characters, brands, dialogue, interface, missions, map, and assets are original. Nothing from the reference is copied into this repository or the game.

**Consequences**

Design notes may compare a quality bar in words. They do not include extracted assets, transcribed lines, traced maps, or cloned mission scripts. Provenance review rejects material that cannot be shown to be original or properly licensed.

### ADR-0004: The opening geography is four real places

- Status: Accepted
- Date: 2026-12-03

**Context**

An open-world project needs a bounded first map. The team’s first obligation is accuracy to Dhaka, not a fictional street grid.

**Decision**

The first playable area is Mirpur 10, Mirpur 11, Pallabi, and Agargaon, represented with geographically accurate road geometry. Extents and feature detail are research outcomes, not invention.

**Consequences**

Milestone 2 cannot substitute a handmade street layout for the real network. Geometry enters `data/catalogue/` only with a matching row in [`ASSET_SOURCES_AND_LICENSES.md`](ASSET_SOURCES_AND_LICENSES.md). Expanding past these four places waits for Milestone 5.

## TODO

- [ ] Add ADR-0005 and later records for the coordinate reference, the world data model, and the engine, each in the format above.
- [ ] Link superseded records instead of editing their decision text.
- [ ] Choose a licence for original project text and code, and record it here once the team accepts it.
- [ ] Note the pull request that accepted each future ADR in the record.
