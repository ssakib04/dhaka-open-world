# Story and missions

Original story, characters, and mission outlines for Dhaka Open World. The Story & Mission Designer owns this directory. Premises are written for Dhaka and do not reuse plot or characters from any reference game.

Drafts in this folder:

- [`00-overview-and-pillars.md`](00-overview-and-pillars.md) — pillars, tone, id and verification tags
- [`01-storyline.md`](01-storyline.md) — "The Water Ledger"
- [`02-characters.md`](02-characters.md) — cast (`CH-###`)
- [`03-narrative-progression.md`](03-narrative-progression.md) — chapters and gates
- [`04-environmental-storytelling.md`](04-environmental-storytelling.md) — props, radio, weather presentation
- [`05-cultural-authenticity-checklist.md`](05-cultural-authenticity-checklist.md) — review checklist

Mission structure and the Milestone 2 slice are in [`docs/missions/`](../missions/00-mission-framework.md). The 31 Dec ship cut is [`docs/missions/05-ship-scope-dec31.md`](../missions/05-ship-scope-dec31.md). JSON is in [`data/missions/`](../../data/missions/README.md).

Runtime: Godot 4.7.x pending spike S-0 (ADR-001). ADR-002 keeps `libs/` as C++20, so the mission state machine is GDScript without a `Node` in `game/modules/mission/core/`, wrapped by `game/modules/mission/mission_host.gd`. Real Dhaka landmarks and brands may be shown accurately. Fictional organisations stay fictional. Real people, parties, and brands are not defamed.
