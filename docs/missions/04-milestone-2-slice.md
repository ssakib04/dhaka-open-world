# 04 — Milestone 2 slice (Mirpur 10 core)

Playable subset of the story for the first mission build. The full arc stays in `docs/missions/01-main-mission-concepts.md` and `docs/missions/02-side-activities.md`. Runtime data for this subset is engine-free JSON in `data/missions/`.

Sources for the box this slice has to fit (architecture commit `57b2845`, ARCHITECTURE.md §6 and INTEGRATION_GUIDELINES.md §7). Those numbers are Proposed there, except the Owner's hardware and the Godot approval:

- Dev machine: MacBook Air M2, 8 GB unified RAM, the only machine. Demo ships on Mac and Windows. Free tools only.
- Dense core: **0.5 km × 0.5 km around the Mirpur 10 circle**, inside a streamed area of about 1 km². Tiles are 256 m. Coordinates are ADR-007 ENU metres once Geo deliverable G1 exists. This slice does not invent the anchor lat/lon.
- Player on foot plus **one** drivable vehicle type.
- World while the slice runs: **≥ 60 animated** pedestrians and **≥ 400 statistical** pedestrians; **≥ 30** simulated vehicles, **≤ 12** of them full mesh, **≤ 4** full physics. LOD caps used here: Animated ≤ 60, Full ≤ 8, Statistical/Lite ≤ 400.
- One mission of about **5 minutes**, plus save/load. Target 30 fps at 1280×720 internal, upscaled, heat-soaked, game process ≤ 3 GB.
- Godot 4.7.x pending spike S-0. Mission logic belongs in `libs/dow_mission`. The adapter `game/modules/mission` is not written in this change.

## What ships in the slice

| File | Role | Where it plays |
|---|---|---|
| `data/missions/m-004.json` | The 5-minute mission. Compressed **M-004** (tea-stall adda) plus the in-core drive from **M-005**. | `L-011` Apa'r Cha, `L-017` Shaheen, `L-010` circle, `L-016` PKS stand |
| `data/missions/sa-002.json` | Adda Hours, after the mission. | `L-011` |
| `data/missions/sa-008.json` | Fare Tales, CNG only, after the mission. | `L-010` to `L-014` and back |

Playable character is Nila (`CH-001`) only. Imran is not switched to. Ambient traffic uses the same class as the player so the build does not carry a second vehicle mesh.

**Proposed vehicle class:** `cng`. Nila's Act I vehicle, and one mesh can fill the player slot and the 30 ambient vehicles. Vehicle & Traffic has not published a class id. If they pick another single type, only that string changes. Rickshaw, van, bicycle, bus, and truck stay out of Milestone 2.

`[TV-GEO]`: `L-010`, `L-011`, `L-014`, `L-016`, and `L-017` are *candidates* for the square. If the Geo Researcher places any of them outside the 0.5 km × 0.5 km core, the objective stays, and the volume moves onto the circle. No coordinates are stored until G1.

## Beat sheet for M-004 (about 5 minutes)

The full-arc M-004 is a long adda with three rumour tables and a stamp puzzle, gated on M-003. The file in `data/missions/` is the short form. It starts from `FLAG_NEW_GAME`.

| Stage | Time box | What Nila does | Vehicle |
|---|---|---|---|
| S1 | ~90 s | Walk into Apa'r Cha. One conversation with Rahela. One rumour (the circle floods when a delivery stalls). | On foot |
| S2 | ~60 s | Walk to Shaheen (`L-017`) and take a wrapped pump part. | On foot, then enter the CNG |
| S3 | ~90 s | Drive that CNG around the circle to `L-010` through one jammed arm. Traffic sergeant gestures. Soft time limit 180 s. | CNG |
| S4 | ~30 s | At the PKS stand (`L-016`): persuade Gola, pay (standing down), or take the other arm of the circle. No fight. | CNG, stopped |
| S5 | ~30 s | Drive back to the tea stall. Rahela closes the scene. `FLAG_M004_DONE`. | CNG |

Save checkpoints are the stage starts (Gameplay's save section, once it exists). Failure is soft: a late arrival cuts the cash placeholder (৳200) in half. The mission does not fail the player for a slow conversation.

## Peak simultaneous counts

Counts are the **whole scene**, ambient crowd included, not a second crowd stacked on the mission cast. Scripted characters use `set_scripted` so the crowd system does not recycle them. They sit inside the Full cap.

| Content | Full (scripted) | Animated | Statistical | Vehicles simulated | Full mesh | Full physics | Class |
|---|---:|---:|---:|---:|---:|---:|---|
| M-004 | 4 (Rahela, Shaheen, Tanvir, Gola) | 60 | 400 | 30 | 8 | 1 (player CNG) | `cng` |
| SA-002 | 1 (Rahela) | 60 | 400 | 30 | 8 | 0 (on foot; traffic stays kinematic) | `cng` |
| SA-008 | 1 (passenger) | 60 | 400 | 30 | 8 | 1 (player CNG) | `cng` |

All three sit on the Milestone 2 floor (≥ 60 animated, ≥ 30 vehicles, and the ≥ 400 statistical target from ARCHITECTURE.md §6) and inside the caps (Animated ≤ 60, Full ≤ 8, Statistical ≤ 400, full mesh ≤ 12, full physics ≤ 4). No rooftop extras, no convoy, no market chase.

## The ten main missions

| ID | Milestone 2 | Why |
|---|---|---|
| M-001 Morning Fare | Deferred | Starts in Pallabi and drives a corridor longer than 0.5 km. |
| M-002 Power's Gone | Deferred | Mirpur 11 bazaar, and it needs a load-shedding sim Milestone 2 does not have. |
| M-003 Roof Rules | Deferred | Second playable character, Mirpur 11 rooftops, route graph. |
| M-004 Adda | **In the slice, compressed** | Tea stall is a core candidate. Stamp puzzle, three-table rumour hunt, and the M-003 gate are removed. A short CNG loop is added so the one vehicle is actually driven. |
| M-005 Circle Gridlock | **Rescoped, not its own file** | The full mission ends in a Pallabi lane, uses CNG, rickshaw-van, and bicycle, raises water, and runs a 90 s defend. Milestone 2 keeps only "drive one CNG around the circle", as stages S3–S5 of `m-004.json`. `M-005` stays reserved for the full mission later. |
| M-006 Photocopy Row | Deferred | Agargaon offices and a metro boarding. |
| M-007 Taltola Tonic | Deferred | Market foot-chase outside the core; crowd and rain over the slice. |
| M-008 Pillar Run | Deferred | Night truck convoy on the metro corridor; several vehicle classes. |
| M-009 Flood Tide | Deferred | Four areas, water volumes, parallel sites. Over the pedestrian cap if every site is populated. |
| M-010 Open the Ledger | Deferred | Blackout, rooftop mast in Pallabi, multi-character finale. |

Citywide placeholders M-011 through M-016 stay reserved and unauthored.

## Side activities

| ID | Milestone 2 | Why |
|---|---|---|
| SA-001 Goli Race | Deferred | More than one vehicle class, and a race density mode. |
| SA-002 Adda Hours | **In the slice** | Dialogue at `L-011` after M-004. No new vehicle. |
| SA-003 Rooftop cricket | Deferred | Mirpur 11 rooftop, minigame. |
| SA-004 Kite flying | Deferred | Wind sim and rooftops. |
| SA-005 Bazar Run | Deferred | Market minigames; the kitchen market is not assumed to be inside the square. |
| SA-006 Tiffin Run | Deferred | Bicycle, and the route leaves the core. |
| SA-007 Current Aashbe | Deferred | Load-shedding and wiring. Day/night in Milestone 2 is baked, not a power-cut sim. |
| SA-008 Fare Tales | **In the slice, compressed** | CNG passengers only, one loop that must stay inside the core (`L-014` only if Geo places the footbridge there). |
| SA-009 Metro Rush | Deferred | Station systems and a second mode of travel. |
| SA-010 Street Food Crawl | Deferred | Not required for the 5-minute proof. It could return later without a new vehicle class. |

## Code this change does not add

Module boundaries do not ask for an empty stub. `extensions/mission/` is not an owned path. The next code, on this branch when it is actually implemented:

1. `libs/dow_mission` — parse `data/missions/*.json`, advance stages, store flags, emit spawn **requests** and `Dow.Mission.Started` / `Dow.Mission.StageComplete` on the engine-free event bus. No Godot headers. Engine-free unit tests.
2. `game/modules/mission` — GDScript host (`IMissionHost`) that forwards those requests to Gameplay. It must not spawn nodes itself (ARCHITECTURE.md §5).
3. Gameplay — bridge the events, and a mission section on `IDowSaveParticipant`. The section's field list is still open (§13 of the framework).
4. Architect — optional copy of the schema in `docs/missions/00-mission-framework.md` §9.1 to `data/schemas/mission.v0.schema.json`. That directory is theirs and is empty on commit `57b2845`.
5. Vehicle — one class id. This slice uses `cng` until they name another.
6. NPC — honour the peaks above.
7. Geo — G1 anchor, and a yes/no for each candidate location inside the 0.5 km square.

## Decisions where these notes and the architecture docs disagree

Recorded so a reviewer can see the choice. The architecture files were not edited.

1. **No mission schema file.** `data/schemas/` is not in commit `57b2845`. JSON here follows `docs/missions/00-mission-framework.md` §9.1, plus semver `schema_version` and `generator` from INTEGRATION_GUIDELINES §2.
2. **String ids vs `DowId`.** Mission ids stay `M-004` / `CH-003`. Runtime actors get a `uint64` from the factory. This data does not mint those integers.
3. **`docs/missions/` is not on the ownership table.** Architecture names `docs/story/`, `data/missions/`, `libs/dow_mission/`, and `game/modules/mission/` for this role. The design notes stay in `docs/missions/` because that is where the previous draft and this slice were asked to live.
4. **One 5-minute mission vs a ten-mission arc.** The arc is kept as prose. The build gets one compressed mission, as §6 asks.
5. **M-004's prerequisite.** Full arc: `FLAG_M003_DONE`. This file: `FLAG_NEW_GAME`, because M-001–M-003 are deferred.
6. **Real landmarks.** Older sentences in these drafts limited the city to landmark *types* and banned real brand names. ADR-009 allows real landmarks and brands, without defamation and without unlicensed logo art. Antagonist organisations stay fictional.
7. **Vehicle class** is a proposal (`cng`), not an architecture decision.
