# 04 — Crowd simulation, LOD tiers and the 1.5 ms budget

**Status:** Draft v0.3 (Architect rulings folded in). Tags: **[A]** Architect docs, **[Architect ruling]**, **[P]** still-unconfirmed proposal, **[Q]** still open.

## 1. Goal

The street should read as crowded where it is crowded, with the Architect's fixed ceilings: **<= 1.5 ms of engine-free crowd logic plus adapter sync for 460 pedestrians = <= 400 Statistical/Lite + <= 60 Animated + <= 8 Full** [A: INTEGRATION §7; Architect rulings 1 and 11]. Heat-soaked, on the M2 Air at 30 fps / 1280x720. Engine animation, character physics and rendering are **outside** this 1.5 ms. Windows is covered by scaling those numbers, not by measurement [A: ADR-010].

## 2. v1 tiers mapped to ADR-006 tiers

| v1 tier | Architect tier [A: ADR-006, `NpcLod`] | Cap [A] | Meaning in v0.2 |
|---|---|---|---|
| L0 Hero | **Full** | <= 8 | Full behaviour, perception, interaction, physics body, full animation |
| L1 Simulated | **Animated** | <= 60 | Skinned character, simple navigation, avoidance, crossing, thin utility |
| L2 Proxy | **Lite** | shares <= 400 with Statistical | SoA row walking a network edge, one MultiMesh, no physics |
| L3 Flow | **Statistical** | shares <= 400 with Lite | No entity; counted per sidewalk segment; slot positions are a pure function of time/seed; MultiMesh billboards/low-poly |
| L4 Culled | **not a tier** | n/a | See §3 |

`NpcLod` has exactly four values and this role does **not** ask for a fifth [A: INTEGRATION §3.4]. v1's flow fields are replaced by per-segment counts (Statistical); v1's "Proxy follows a canned stream" is Lite.

## 3. What "Culled" means now [P]

Culled is **the absence of simulation**, not a state an entity is in. A zone/segment that is outside the loaded ring, behind the player and out of the camera, or over budget keeps only a **count debt** (target minus live) in the director's per-zone record. When the area wakes or the player turns, the director spawns toward the target mix at **cull-safe points** (behind the camera, in doorways or alley mouths, at tile edges), never in the fovea. No `NpcLod::Culled` value, no per-person data, no `DowId` is kept for culled people. Ambient peds are therefore never saved [P] (see 08 §5).

## 4. Tier rules [P]

- **Promotion order**: Statistical -> Lite -> Animated -> Full by distance to the player, camera visibility, importance (scripted via `set_scripted`, in a pursuit, just interacted with, blocking the player), and remaining tier cap. Demotion is the reverse with **hysteresis** (inner/outer radius plus a minimum dwell time) so agents do not flicker.
- **Seamless identity**: archetype, mesh/palette seed and scale live on the Lite row and above and survive promotion. A Statistical slot that is promoted gets a Lite row whose seed derives from `(segment seed, slot index)`, so the person looks the same on the way up.
- **Cap enforcement**: when a cap is full, promotion candidates are ranked by importance then distance; the lowest-importance occupant is demoted first. Scripted NPCs are never demoted below Animated while within the active radius.
- **No ghosting**: Statistical and Lite agents must be promoted before the player's body or a vehicle can touch them. The wake radius for Statistical->Lite is larger than the player's maximum speed times the promotion lead time [P].
- **Archetype-aware slots**: the near-field (<= 68 Animated+Full) is spent where reading matters: tea stalls, stands, junction crossings, market aisles the camera faces.

Initial radius proposals (metres, to tune against S-0/T3): Full <= 12, Animated <= 40, Lite <= 120, Statistical to the view distance [A: 300 m dense core, low-detail tiles to 600 m]; hysteresis +/- 15 %. These are placeholders, not measured.

## 5. Budget split inside 1.5 ms [P]

### 5.1 Allocation
**[Architect ruling 1]** This split is **accepted as Proposed** (still a design allowance, not a measurement). All figures are heat-soaked allowances for the 8 GB M2 Air, in ms per rendered frame (33.3 ms frame), amortised over the round-robin cadence in 01 §5. They sum to exactly 1.5 ms of **engine-free logic plus adapter sync**.

| Slice | ms | Notes |
|---|---:|---|
| Population director, tiering, spawn/despawn, zone density | 0.15 | runs every tick but touches counts and candidate lists only |
| Statistical segment update | 0.08 | few hundred segments; slot positions evaluated lazily when writing buffers |
| Lite (SoA edge-follow) | 0.40 | design mix up to ~250 Lite -> about 1.6 us per agent per frame |
| Animated (avoidance, crossing, thin utility) | 0.30 | <= 60 -> about 5 us per agent per frame |
| Full (full utility/task graph, perception, interaction) | 0.20 | <= 8 -> about 25 us per agent per frame |
| Perception and event dispatch (shared) | 0.05 | bus subscription fan-out, capped ray queries |
| Adapter sync | 0.12 | writing MultiMesh buffers (about 460 x 12 floats), transforms for <= 68 pooled nodes, stat counters |
| **Reserve (thermal / spikes)** | **0.20** | the Architect wants >= 5 ms unallocated at frame level and a 70 % design margin vs cold-run capacity [A: §7, ARCH §8] |
| **Total** | **1.50** | |

### 5.2 How the 400 is split between Statistical and Lite
The Architect caps Statistical + Lite at 400 combined, not each. Statistical costs far less per pedestrian than Lite, so the director must budget by **cost units**, not only counts [P]. Default design mix for the M2 core: about 200 Lite + 200 Statistical. A hard maximum of ~250 Lite is implied by the 0.40 ms slice at ~1.6 us each; if the measured Lite cost is higher the Lite cap shrinks and Statistical grows. Counts are therefore driven by measured `logic_ms` with the 1.5 ms ceiling as the governor: if the moving average exceeds 1.4 ms the director demotes or stops spawning, in this order: Lite-> Statistical, then Animated -> Lite, never below the scripted set.

### 5.3 What the 1.5 ms does and does not include [Architect ruling 1]

The 1.5 ms is **engine-free logic plus adapter sync only**. It **excludes** engine animation evaluation, character physics and rendering. (GDExtension MultiMesh buffer writes and node-transform sync are adapter sync, and *are* inside the 1.5 ms — that is the 0.12 ms slice.)

A **separate Proposed line, "NPC animation + character physics <= 1.5 ms"**, is counted inside the shared **8 ms game-thread total**. S-0 criterion C3 measures **both** lines.

Quick arithmetic for the reader (all Proposed): crowd logic 1.5 + NPC anim/physics 1.5 + Traffic logic 1.0 + tile streaming <= 3.0 amortised = 7.0 of the 8.0 ms, leaving about 1.0 ms for gameplay and other systems, plus the frame-level >= 5 ms unallocated GPU/CPU safety margin [A: §7]. Godot `NavigationServer` calls, if used at all, are not charged to the crowd-logic 1.5 ms; they would fall under anim/physics or the remaining game-thread budget [P, not ruled].

### 5.4 Memory, draw calls and triangles (proposal against [A] limits)
- Process memory <= 3 GB [A]; NPC sim data target <= 16 MB (460 agents plus tables; actual use is far smaller) [P].
- Draw calls <= 1,500 total [A]; NPC target <= 200: MultiMesh draws for Statistical/Lite (tiles in range x archetypes, aim <= 64), <= 60 skinned characters (one or two surfaces each), <= 8 Full [P].
- Triangles <= 2 M total [A]; NPC target <= ~0.52 M: Animated 60 x 4,000 = 240,000; Full 8 x 10,000 = 80,000; Lite 200 x 500 = 100,000 plus Statistical billboards (< 100,000) [P]. Needs agreement with Environment Art and QA.
- Character assets live in `game/assets/characters/**`, small `.glb`, free-licence or procedural, provenance recorded [A: ADR-004/009].

### 5.5 Verification plan
Unit/determinism tests on CI T1 (Linux, macOS arm64) and T5 (Windows) [A]. **Performance is judged only by local T3 heat-soaked runs** on the Owner's Mac, recorded as small committed JSON [A: ADR-008]. S-0 criterion C3 (400 instanced + 60 animated + 30 vehicles; game-thread logic <= 8 ms, and **both** the crowd-logic 1.5 ms and the NPC anim/physics 1.5 ms) is the first measurement [Architect ruling 1]. Until then every number in the split stays Proposed, not measured. This role has not run any benchmark.

## 6. Density director [P]

Inputs: zone target density by `IWorldClock` (time of day in M2) [Architect ruling 7], the optional per-tile `density` grid when present [Architect ruling 5], any `density_hint`, `landuse.kind`, `ICrowdBudget` (max per LOD, spawn radius, density multiplier per zone) [A], wanted pressure (see 07), weather if later provided. Output: per-zone target, count debt, role mix. It adjusts counts, not individual routes.

## 7. Presentation hooks

Per instance: ENU position (converted by `DowCoord` in the adapter only), heading, gait/animation tag, archetype/palette seed, tier. Statistical and Lite write directly into a MultiMesh buffer; Animated/Full drive pooled nodes. Voice/bark budget belongs to Audio via events [A].

## 8. Debug and counters

`dow_stat/npc/*` counters (01 §10) feed QA's perf capture [A pattern]. A debug overlay scene in `game/modules/npc/` shows tier counts, budget use and promotion churn.

## 9. QA's draft density numbers — closed

**[Architect ruling 11]** INTEGRATION_GUIDELINES §7 stands: **460 simulated pedestrians with at most 60 animated**. QA's "<= 50 visible" is a draft figure; the Architect is telling QA to align after S-0. This role designs to 460 / 60 / 8.

## 10. Answered vs open

Answered: four tiers and caps; 1.5 ms is logic + adapter sync only, with a separate Proposed anim/physics 1.5 ms inside the 8 ms total; the split is accepted as Proposed [Architect ruling 1]; 460 / at most 60 animated stands, QA's <= 50 is a draft [ruling 11]; optional per-tile `density` grid is a requested tile layer [ruling 5].
Open: Statistical/Lite split and radii after S-0 (measured) [P]; Lite animation technique [Q]; weather [Q].
