# Dhaka Open World

Dhaka Open World is an original, geographically accurate open-world action game set in Dhaka, Bangladesh. The player walks and drives through a city whose streets, neighbourhoods, and public life follow the real city, beginning with one connected playable area: Mirpur 10, Mirpur 11, Pallabi, and Agargaon. The standard for density, driving, and systemic play is contemporary open-world action. Grand Theft Auto VI is a quality and gameplay reference for that standard only. Story, characters, brands, interface, map, and assets of this game are original and are never taken from that reference.

This repository is the single source of truth. Vision, architecture, geography, backlog, technical decisions, and asset provenance count only when they are recorded here.

No game engine is selected. The tree holds documents and empty working directories. Engine project files stay out until an architecture decision record accepts an engine.

## First playable area

The opening district is these four real places, played as one area:

- Mirpur 10
- Mirpur 11
- Pallabi
- Agargaon

Extents, road geometry, and which real places are in bounds are research, not assumptions in this bootstrap. They land in the repo only with a row in [`ASSET_SOURCES_AND_LICENSES.md`](ASSET_SOURCES_AND_LICENSES.md).

## Repository map

| Path | What it holds |
| --- | --- |
| [`ARCHITECTURE.md`](ARCHITECTURE.md) | System boundaries. Engine choice stays deferred. |
| [`PROJECT_ROADMAP.md`](PROJECT_ROADMAP.md) | Milestones 1–6. |
| [`AGENT_RESPONSIBILITIES.md`](AGENT_RESPONSIBILITIES.md) | Role, owned paths, branch, and status. |
| [`DEVELOPMENT_BACKLOG.md`](DEVELOPMENT_BACKLOG.md) | Work under those milestones. |
| [`TECHNICAL_DECISIONS.md`](TECHNICAL_DECISIONS.md) | Architecture decision records. |
| [`ASSET_SOURCES_AND_LICENSES.md`](ASSET_SOURCES_AND_LICENSES.md) | Provenance register for every external input. |
| [`INTEGRATION_GUIDELINES.md`](INTEGRATION_GUIDELINES.md) | Branching, review, ownership, and merge rules. |
| [`CONTRIBUTING.md`](CONTRIBUTING.md) | How to propose a change. |
| [`CHANGELOG.md`](CHANGELOG.md) | Notable changes. |
| [`docs/`](docs/architecture/README.md) | Design and research notes by discipline. |
| [`tools/worldgen/`](tools/worldgen/README.md) | Future world-generation tooling. |
| [`data/catalogue/`](data/catalogue/README.md) | Future licensed geographic catalogue. |
| [`tests/`](tests/README.md) | Future automated tests. |

## TODO

- [ ] Confirm official names, extents, and connectivity of Mirpur 10, Mirpur 11, Pallabi, and Agargaon from sources that can be licensed for the game.
- [ ] Accept an engine in [`TECHNICAL_DECISIONS.md`](TECHNICAL_DECISIONS.md) before any engine project files are added.
- [ ] Name the person accountable for each role in [`AGENT_RESPONSIBILITIES.md`](AGENT_RESPONSIBILITIES.md).
- [ ] Choose a licence for original text and code written in this repository.
