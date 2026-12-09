# Story and missions

Original story, characters, and mission outlines for Dhaka Open World. The Story & Mission Designer owns this directory. Premises are written for Dhaka and do not reuse plot or characters from any reference game.

Drafts in this folder:

- [`00-overview-and-pillars.md`](00-overview-and-pillars.md) — pillars, tone, id and verification tags
- [`01-storyline.md`](01-storyline.md) — "The Water Ledger"
- [`02-characters.md`](02-characters.md) — cast (`CH-###`)
- [`03-narrative-progression.md`](03-narrative-progression.md) — chapters and gates
- [`04-environmental-storytelling.md`](04-environmental-storytelling.md) — props, radio, weather presentation
- [`05-cultural-authenticity-checklist.md`](05-cultural-authenticity-checklist.md) — review checklist

Mission structure and the Milestone 2 slice are in [`docs/missions/`](../missions/00-mission-framework.md). Engine-free JSON for that slice is in [`data/missions/`](../../data/missions/README.md).

Runtime alignment (architecture commit `57b2845`, still proposed there except where the Owner has already approved): Godot 4.7.x pending spike S-0 (ADR-001). Mission rules belong in `libs/dow_mission` with no engine headers. The Godot adapter is `game/modules/mission`. Neither is implemented in these notes. Real Dhaka landmarks and brands may be shown accurately. Fictional organisations stay fictional. Real people, parties, and brands are not defamed.
