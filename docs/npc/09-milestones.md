# Milestones

**Status:** Draft v0.1 — planning only. Nothing here is implemented, committed, or tested.

Work enters the repository only after GTA-1's "repo ready" note, on `feature/npc-ai`, through a cloud agent. Source skeletons wait on Chief Architect conventions. Dates are left open on purpose.

## M0 — Design freeze and contracts (this pass and the next review)

- This document set reviewed by GTA-1, Chief Architect, World Gen, and Vehicle/Traffic.
- Interface names in [dependencies](08-dependencies-interfaces.md) accepted or revised.
- Engine and conventions published (Architect). Engine-specific mapping notes updated; still no unsolicited source tree.
- Open questions in the README either answered or explicitly deferred.

**Exit:** A short "contracts v1" note. NPC may scaffold modules only after conventions exist.

## M1 — Vertical slice: one street that feels walked

- Population director fills one authored or generated block toward a density target.
- L0/L1 commuters traverse a footway graph, with carriageway overflow if a sidewalk is blocked.
- Formal and mid-block crossing with a first gap-acceptance hook to Traffic (or a stub if Traffic is not ready — stub must be obvious in debug).
- LOD promote/demote between L1 and L0 in a ring around the player.
- Debug counts and path-fail logging.

**Exit:** A captured walk along one mixed street at peak and at night, with pedestrians clearly using kerbs and gaps. Not a city-wide sim.

## M2 — Roles and ambient life

- All six v1 archetypes as data: commuters, vendors, students, rickshaw pullers (idle/stand/tea even if hail is stubbed), shoppers, tea-stall loiterers.
- Schedules bias utility; tea-stall slots and vendor pitches occupy space.
- Student groups and pack crossing.
- Weather shelter if the clock/weather signal exists.

**Exit:** A market street and a tea stall read as themselves, not as generic wanderers.

## M3 — Crowd scale

- L2 proxies and L3 flow fields; L4 cull debt.
- Think-budget enforcement and director hysteresis.
- Market aisle regime (tight avoidance, density caps).
- Presentation hooks for instancing (with the rendering owner).

**Exit:** Agreed caps are hit on a dense junction without breaking the near-player read. Numbers come from the Architect's budget, not from this doc's placeholders.

## M4 — Pedestrian–vehicle negotiation

- Shared intent / query API used for real, not stubbed.
- Weaving in creep-speed traffic, walk-along kerb occupancy, horn as a masked social signal.
- Near-miss and strike events with non-comedic consequence hooks.
- Hail/board contract for rickshaws if Traffic is ready; otherwise remain at stand-idle.

**Exit:** A jam and a mid-block cross can be watched without ghosting or bowling-pin hits.

## M5 — Perception and wanted ladder

- Sight / hearing / memory on L0/L1, witness packets.
- Everyday junction duty and light patrol.
- Wanted levels 0–5 as specified, detention-first, with decay and stand-down.
- Traffic requests for backup, search, and modest road blocks.

**Exit:** A hit-and-run (or a clearly visible crime, whatever gameplay exists) produces local attention, a chase or search, and a clean escape-or-detention ending. No lethal default, no real-unit branding.

## M6 — Polish and events

- Tune role mixes per district with World Gen's final density curves.
- Friday / weather / peak table pass; optional festival corridor hook.
- Audio beds, bark budget, animation coverage with art.
- Sensitivity review of depiction (work, gathering times, police).
- Performance pass.

**Exit:** Playable living-city loop good enough to sit under other gameplay, with a punch-list rather than missing pillars.

## Explicitly out of these milestones

- Source on `main`.
- Opening a pull request from this design pass.
- Engine selection by this team.
- Dialogue trees, player-as-police, armed-escalation fantasy, corruption comedy, street-children roles, and city-wide persistence of every civilian.

## Suggested first questions to close after "repo ready"

1. Architect: engine, module layout, budgets.  
2. World Gen: graph / mesh / POI schema and a sample tile.  
3. Traffic: query and hail API, rickshaw split.  
4. GTA-1: wanted fail-flow and whether weapons exist in the design at all.

