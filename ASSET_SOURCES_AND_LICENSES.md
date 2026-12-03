# Asset Sources and Licenses

This document is the provenance register for Dhaka Open World. It exists so every external asset, dataset, reference extract, font, sound, and photograph has a known source, licence, and attribution duty before anyone builds on it. Original work written in this repository is not listed here. An empty register means no external asset has been accepted.

Nothing from a reference game is registered, because those materials are not sources for this project. See ADR-0003 in [`TECHNICAL_DECISIONS.md`](TECHNICAL_DECISIONS.md).

## Register

| Asset / source | URL | Licence | Attribution required | Date checked | Status |
| --- | --- | --- | --- | --- | --- |
| *(none registered)* | | | | | |

Status values to use when rows are added: `proposed`, `accepted`, `rejected`, `withdrawn`.

## TODO

- [ ] Define who may change a row from `proposed` to `accepted`, and which role reviews the licence text.
- [ ] Define required attribution format for credits, and where credits will live in the game once an engine exists.
- [ ] Add the first geographic source rows before any file lands in `data/catalogue/`.
- [ ] Record the date checked as the date the licence text was actually read, and re-check when a source’s terms change.
- [ ] Decide how generated derivatives (processed road meshes, baked audio) point back at the source rows they came from.
- [ ] Reject any row whose licence cannot be used in a shipped game, and say so in the status.
