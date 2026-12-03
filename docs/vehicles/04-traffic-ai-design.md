# 04 — Traffic AI design

Engine-agnostic. Consumes a **lane/road graph from World Generation** (spec not yet defined — proposed requirements in `06`). All numeric behaviour parameters are **[TUNE]** unless tagged; real-world calibration targets are tagged with sources.

The first network is the opening area: Mirpur 10, Mirpur 11, Pallabi, and Agargaon ([ADR-0004](../../TECHNICAL_DECISIONS.md)). Traffic itself is Milestone 3, not Milestone 2 ([`PROJECT_ROADMAP.md`](../../PROJECT_ROADMAP.md)). Traffic is **left-hand** (project decision: Bangladesh drives on the left). The era is present-day Dhaka. Agent counts, LOD radii, and the physics step below are **[TUNE] proposals** for a MacBook Air M2 (entry-level Apple Silicon laptop GPU, unified memory, no dedicated VRAM), not measurements. The engine is still unselected.

## 1. What Dhaka traffic is (evidence that drives the design)
- **Lane-less and heterogeneous**: no lane discipline, variable lane widths (average ≈3.25 m in one study), cars, buses, CNGs, motorcycles, rickshaws sharing the same carriageway [S46,S47]; NMVs usually occupy the curb-side lane but mix with motor traffic at intersections [S45].
- **Slow**: average travel speed 6.4 km/h in the morning peak [S40]; below 5 km/h on major central roads at evening peak [S42]; 11 km/h on roads with rickshaws vs 20 km/h without [S44].
- **Slow vehicles matter**: NMVs ≈20 % of vehicles at a studied intersection, cutting mean speed 25 % and throughput 30 % [S45].
- **Aggressive/weaving**: 2013 survey of Dhaka leguna/CNG drivers (n=500, self-reported): racing 55 %, weaving 49 %, failing to yield 44 %, driving too closely 31 %, running red lights 20 %, ignoring stop signals 10 %; 77 % say they both overtake and are overtaken depending on situation [S49]. Overtaking is common near slow vehicles [S52].
- **Signals are weak**: of 70 signalised intersections surveyed, 84 % fixed-time; 47 % of intersections police-controlled by hand; signals in old Dhaka mostly non-operational; pedestrian signals off at 59 % of approaches [S50]. Where automatic signals exist, drivers still wait for the police hand signal [S51]; earlier research reportedly found signals disobeyed ≈90 % of the time [S51, secondary quote]. One Uttara intersection study found channelisation alone cut delay by up to 40 %, and channelisation plus optimised fixed-time signals got delay under 40 s/vehicle and queues down >70 % [S48] (design implication: when a junction *is* well-controlled, compliance should be high).

→ Design stance: model **continuous lateral position within a road corridor**, assertive personas, and **negotiated, signal-optional intersections**. Do not simulate strict lanes.

## 2. Architecture overview
```
World Gen road graph ──► TrafficNetwork (runtime, per streamed chunk)
                              │ edges (centerline, width, nominal lanes), nodes/junctions, lane connectors, signals/police posts, stops
                              ▼
Spawner / Despawner (demand + LOD)  ──►  Agents (class, persona, route)
                              ▼
Strategic: route (A* on edge graph, cached)
Tactical:  longitudinal (IDM) + lateral (corridor/sublane gap seeking) + junction negotiation
Operational: path-following controller (pure pursuit + speed profile) → ControlState
                              ▼
Sim tiers: Full physics / Kinematic / Statistical  (see §8)
```
All agents are data-oriented structs (SoA) updated in jobs/threads where the engine allows; per-edge spatial buckets by longitudinal position `s` for neighbour queries (sorted lists per edge).

## 3. Inputs from the road graph (summary; full list in `06`)
World Gen's export below is a **proposal pending the Architect**. There is no per-edge `targetSpeed`; free speed comes from the class defaults in §4.

- Edges: centerline polyline (3D), direction, road class, `speedLimit` only where a source has one, surface. v1 width is constant `widthL` / `widthR` per edge class: usable carriageway width, not lane width, each with `widthL_src` / `widthR_src`, plus an optional per-edge `widthOverride`. `nominalLaneCount` is a hint only where a lanes tag exists.
- Nodes/junctions: polygon, connectors, control enum `uncontrolled` (default; replaces `none`) | `give_way` | `stop` | `signal` | `police` | `roundabout`. `police` is a hand-authored overlay; OSM will not tag it.
- POIs snapped as `(edge, s, side)`. Turn restrictions, `give_way` features, and `traffic_calming` are still to come from World Gen.
- Alleys: `alley_src: heuristic` (a width heuristic; the cutoff was not stated). Until real data exists, alleys allow only `cng_auto`, `cycle_rickshaw`, and `moto_125`.
- Chunks: 256 m, halo at least 48 m, stable int64 directed-edge and junction ids, manifest `drivingSide: "left"`. A junction polygon that touches a chunk is fully present in both neighbours. A boundary-crossing edge keeps one id.
Because lane tags are sparse, **lanes stay soft guidance**: where `nominalLaneCount` exists it only seeds lateral slots, and agents may use any offset inside the carriageway widths. MRT-6 piers are hard occupancy (hand-authored obstacle polygons).

World Gen-reported tag coverage for the **Mirpur 10 OSM box only** (not city-wide, not an `[SRC]`/`[EST]` in `07`): 146 vehicle ways; lanes tagged on 16%; maxspeed 7.5%; width 2.7%; surface 95% tagged; 5 signals; 8 crossings; 5 bus stops; no median objects in OSM.

### 3.1 MRT Line-6 viaduct (opening area)
DMTCL describes MRT Line-6 as elevated (উড়াল), 21.26 km. The published station list order includes Pallabi, Mirpur 11, Mirpur 10, and Agargaon. The alignment text runs from Uttara 3rd phase through Pallabi and along the west side of Rokeya Sarani via Khamarbari toward Farmgate [S55]. The opening area is those four places, so the viaduct is in this network. Where the guideway and stations sit inside the playable extents is for Geo to trace. This note adds no coordinates.

Traffic and geometry constraint, as World Gen proposed it (pending the Architect, not a surveyed cross-section): the viaduct and the piers are hand-authored obstacle polygons with clearance values. Lane layout goes around those polygons. [S55] does not give clearance metres, pier size, or pier spacing, and the World Gen reply did not either. Those values stay empty here.

`bus_brt` is a deferred catalog entry. The present-day opening area has no BRT, so there is no BRT lane graph in this network.

## 4. Longitudinal model
- Base: **Intelligent Driver Model** [S54]: `a = a_max·[1 − (v/v0)^4 − (s*/s)²]`, `s* = s0 + v·T + v·Δv/(2√(a_max·b))`.
- Per-class parameters (starting points, [TUNE]):

| Class | v0 (free, km/h) | a_max (m/s²) | b comf. (m/s²) | T (s) | s0 (m) | Notes |
|---|---|---|---|---|---|---|
| cycle_rickshaw | 10 (≤12 [S7,S8]) | 0.3 | 1.0 | 0.8 | 0.5 | tiny headway; hugs curb |
| cng_auto | 35 (≤63 [S2]) | 1.0 | 2.5 | 0.7 | 0.5 | tail-gates |
| moto_125 | 45 | 2.0 | 3.0 | 0.5 | 0.3 | filters |
| car | 40 | 1.5 | 3.0 | 0.9 | 0.8 | |
| leguna | 35 | 0.9 | 2.0 | 0.6 | 0.4 | races buses [S29] |
| bus_city | 30 | 0.6 | 1.5 | 0.9 | 1.0 | stops anywhere |
| truck | 30 | 0.4 | 1.2 | 1.0 | 1.5 | |
| ambulance | 50 | 1.5 | 3.0 | 0.6 | 0.5 | siren |

  Road-class modifiers scale `v0` so that **simulated mean speeds match** the calibration targets: arterial peak ≈ 5–10 km/h, off-peak 15–25 km/h; rickshaw-free corridors ≈20 km/h; with rickshaws ≈11 km/h [S40,S42,S44]. Calibration is done by changing demand/density, not by cheating speed.
- Short effective headway (T ≈ 0.5–0.9 s) is a [TUNE] consistent with crowded, tailgating traffic [S49: 31 % "driving too closely" self-report]; no numeric headway was found for Dhaka (TBD).

## 5. Lateral model (lane-less / weaving)
Inspired by the SUMO sublane model [S53]: continuous lateral position, vehicles occupy width, lateral gap parameters, pushy/assertive/impatient lane-changing, `latAlignment` preference.

### 5.1 Corridor state
Each agent holds `(s, y, ψ)` on its edge: `s` distance along centerline, `y` lateral offset, `ψ` heading error. Usable width is the class `widthL` / `widthR`, or that edge's `widthOverride` when set: carriageway width, not a profile along `s`. Bounds `[yL, yR]` are those constants, cut where a hand-authored obstacle polygon (MRT-6 viaduct or pier) blocks the carriageway.

### 5.2 Occupancy
A per-edge lateral occupancy structure (e.g. interval lists along `s` buckets of ≈1 m, or a coarse grid with 0.25 m lateral resolution — SUMO notes resolution must be ≤ the narrowest vehicle's width [S53]; narrowest here is the 0.76 m motorcycle [S27] ⇒ 0.25 m resolution is adequate) lets the agent test "is the stripe `[y−w/2−gapLat, y+w/2+gapLat]` free for the next L metres?".

### 5.3 Decision (every 0.2–0.5 s per agent, staggered)
1. Compute for several candidate lateral targets `y_k` (current, ±0.5 m, ±1.0 m, curb side, centre, other side…): predicted free distance ahead `d_k`, predicted speed `v_k = IDM(d_k)`, risk `r_k` (lateral closing speed), preference cost `c_k(persona)`.
2. Score: `U_k = v_k·dt_horizon − λ_pref·|y_k − y_pref| − λ_risk·r_k − λ_switch·|y_k − y|`.
3. Pick best; move laterally with max lateral speed `v_lat,max = a + b·v` [TUNE: 0.6 + 0.05·v m/s] and lateral acceleration limit (pattern from SUMO's `lcMaxSpeedLat*`/`lcAccelLat` [S53]).
4. **Assertiveness**: the persona's `assertive`/`pushy` ∈ [0,1] accept smaller gaps and *encroach* on neighbours (neighbour yields laterally by `minGapLat` reduction) — mirrors `lcAssertive`/`lcPushy` [S53]. **Impatience** grows while blocked (up to +50 % assertiveness, `impatienceTime` ≈ 8 s [TUNE]) — mirrors `lcImpatience` [S53].
5. Overtaking: allowed on either side (including via oncoming-side if clear and `oncomingOvertake` persona flag) — plausible given observed Dhaka behaviour [S52] but frequency [TUNE].

### 5.4 Personas (preferred lateral alignment & behaviours)
| Persona | Used by | Preferred alignment | Behaviours |
|---|---|---|---|
| `NMV_curb` | cycle_rickshaw, vans | curb side (left in left-hand traffic) [S45] | drifts toward intersection centre when turning; slow; blocks |
| `weaver` | cng_auto | centre/gaps | min lateral gap 0.15 m; frequent lane-ish switches; honks |
| `filter` | motorcycle | gaps between vehicles, even in queues | goes between queues; ignores marking; may mount footpath at jams (disabled by default) |
| `racer` | leguna, some buses | centre-left | accelerates to pass; cuts in; high pushy [S29,S49] |
| `stopper` | buses | curb for stops | stops wherever passengers wave; pulls out assertively |
| `moderate` | cars | centre | moderate gaps; yields to larger vehicles |
| `heavy` | trucks, big buses | centre | huge swept path, yields little |
| `emergency` | ambulance | any | siren: others partially clear; passes through oncoming lane |
| `police` | NPC | n/a | hand signals (§6.3) |

Percent mixture of personas within a class is a tunable `Persona distribution` per area type (market vs residential vs highway).

### 5.5 Horn
Horn events (AI honks at slower/blocking vehicles; the player's horn at AI) trigger the target agent to evaluate shifting laterally by up to `0.4 m` if its persona is not `heavy` (small effect, mostly audio flavour). Honking frequency reported only 8.6 % as "repeated honking" in [S49]; gameplay frequency is [TUNE].

## 6. Intersections (signal-less Dhaka style)
### 6.1 Control types (from graph)
World Gen's enum, proposal pending the Architect. `uncontrolled` is the default and replaces `none`. The set is `uncontrolled`, `give_way`, `stop`, `signal`, `police`, `roundabout`. `police` is hand-directed and is a hand-authored overlay, because OSM will not tag it [the hand-signal behaviour itself is still the survey in S50]. `give_way` and `stop` are separate values. The Mirpur 10 OSM box has 5 signals (World Gen-reported for that box only).

### 6.2 Uncontrolled junction = negotiated crossing ("nudge and creep")
Each junction has conflict zones from connector overlaps. For an agent approaching:
1. **Claim**: reserve a time window for each conflict zone along its connector based on its predicted arrival `t_arr` and clearance time `t_clear = (zoneLength + vehicleLength)/v`.
2. **Priority score** `P = w_size·mass/size + w_speed·v + w_wait·waitTime + persona.assertive·rand + w_commit·alreadyInside + w_horn·hornRecent`. Larger vehicles and agents already committed win; waiting increases priority (impatience).
3. **Creep**: lower-priority agent keeps rolling at 2–5 km/h into any free gap (physical gap > min) rather than stopping; creeping reduces claim conflicts via lateral adjustments.
4. **Merge/zip**: conflicting streams interleave ~1:1 when gaps small; acceptance gap `g_crit` ranges 0.6–2.5 s by persona (assertive weavers accept short gaps).
5. **Collision avoidance fallback**: if predicted gap < safe at TTC < 1.2 s, emergency brake + horn; small bumps allowed [TUNE] for low-speed contact ("kiss", no damage below threshold).
6. **Gridlock detection**: junction occupancy watchdog; if > N agents stalled > T seconds with no movement (typical T = 12 s [TUNE]), invoke resolution in order: (a) low-priority agents reverse 1–2 m, (b) agents laterally squeeze (reduce gap by 20 %), (c) force-despawn farthest-from-player stalled agent outside view. Real Dhaka junctions do gridlock; allow some *authentic* jams but guarantee eventual dissolution.
7. **Turning**: left turns (the "near" turn in left-hand traffic) are mostly free-flow with yielding to pedestrians; right turns cross opposing flow → use claim-based gaps. **U-turns** at median gaps (World Gen to supply) are common in Dhaka-style roads [EST, general knowledge; needs confirmation].

### 6.3 Traffic police and signals
- **Police controller**: an NPC (or invisible controller) assigns phase `{N-S, E-W, turning}` with random duration 20–90 s [TUNE: Dhaka Stream notes actual signal intervals being increased to 60 s small roads / 120 s major lanes after 15 s proved too short, S51]. Visual: hand signals; AI compliance at police-controlled junction ≈ 95 % (police presence enforces) [TUNE].
- **Auto signals**: fixed-time cycle 60–180 s [TUNE]; compliance parameter per game area `0.3–0.9`; baseline "weak compliance" setting (~0.5) inspired by [S51] "drivers wait for the police hand signal... disobeyed ≈90 %" [secondary], [S49] (red-light running 19.8 % self-report). Because the numbers conflict (20 % self-reported vs 90 % researched), compliance is exposed as a tunable difficulty/realism slider; **default = 0.5 [TUNE]**.
- **Player consequences**: soft (fine/heat) — policy with GTA-1.
- **Pedestrians**: crossing flows reduce the available gaps; pedestrians are a separate system (not in this doc), but traffic network must expose crossing locations.

## 7. Special behaviours
- **Bus stops**: stopper persona pulls to curb zone (or just the edge), dwell 8–25 s [TUNE], blocks left lane partially, passengers board while moving slowly; follower agents overtake right side.
- **Rickshaw stands/CNG stands**: queues of waiting vehicles along curb; spawn slots; entry/exit merges.
- **Parking/double-parking**: width reduction on segment; AI reads obstacles as occupancy stripes.
- **Market streets / alleys**: class `v0` stays the low band in §4 (5–12 km/h, **[TUNE]**). World Gen flags an alley with a width heuristic (`alley_src: heuristic`). They did not state the cutoff. Until real data exists, allowed classes are CNG, cycle rickshaw, and motorcycle. Mixed pedestrians still need a pedestrian system.
- **Emergency vehicles**: siren radius 60 m; others reduce speed and shift lateral by up to 1 m with 70 % probability, some ignore.
- **Breakdowns/stalls**: 1–3 per km of busy arterial per hour [TUNE] to create obstacles (leguna stalls reported [S30]).
- **Monsoon waterlogging**: lowers v0 and increases stalls; needs `surfaceCondition` from World Gen/weather.
- **BRT corridor**: out of scope for the present-day opening area. `bus_brt` stays a deferred catalog entry (`01`). The lane widths in [S19] remain a reference profile only. No BRT platoon or dedicated-lane graph is part of this network.

## 8. Density & LOD optimisation
Proposals for the dev laptop (MacBook Air M2, entry-level Apple Silicon GPU, no dedicated VRAM). All **[TUNE]**, none measured. Total traffic CPU budget ≤ 2.0 ms/frame; ≤ 80 simulated agents active (T0+T1); ≤ 8 with full physics. Per-agent millisecond sketches from the mid-range-PC draft are withdrawn.

| Tier | Radius from player (m) | Behaviour | Update rate | Approx. budget |
|---|---|---|---|---|
| T0 Full physics | 0–30 (≤8 agents; also anything touching the player) | Rigid body + tyres (`02`), full AI, damage | physics 60 Hz proposal (30 Hz fallback, see `02`); AI 10 Hz | share of the 2.0 ms proposal |
| T1 Kinematic | 30–120 | Path-follow on corridor model (`s`,`y`,`ψ`), IDM + lateral decisions, simplified collision (capsule/OBB), visuals with fake suspension/lean | 20 Hz pos, AI 5 Hz | share of the 2.0 ms proposal |
| T2 Edge-flow (macro) | 120–250 | per-edge queues: flow, density, mean speed; individual agents represented only as *proxy dots* (position along `s`, class, no lateral) for far visuals/impostors | 1–2 Hz | tiny |
| T3 Statistical | > 250 / off-screen | edge density state, spawn on approach (by demand & edge capacity) | 0.2 Hz | ~0 |

- **Promotion/demotion**: agent promotes T2→T1→T0 as the player approaches (hysteresis ±10 m **[TUNE] proposal**); demotion preserves `(edge, s, y, speed, class, persona, route)` — the only state needed. T0→T1 requires zero residual rigid-body velocity discontinuity: blend 0.5 s.
- **Spawn/despawn**: spawn behind view frustum/occluders at edge ends or curb slots; despawn when > 300 m or hidden for > 20 s (**[TUNE] proposal** for the dev laptop). Maintain density target per road class & time-of-day: `ρ_target` derived from the calibration targets (mean speed, count) rather than free parameters.
- **Density control**: edges in the peak-hour state accept more agents at lower `v0`; use a **fundamental-diagram** curve `q(ρ)` per road class to cap agents per edge (jam density ≈ 150–200 veh/km/lane for cars, higher for mixed small vehicles [EST]; to be checked against studies, e.g. peak directional flow of 2 676 veh/h on one corridor [S46]).
- **Mixed-class weights**: seed from trip shares (walking excluded): rickshaw 30.1, motorcycle 9.5, bus 9.2, CNG 6.1, car 6, leguna 1.5 [S43] — then adjust per road class (e.g., highways exclude rickshaws), per time of day. Must be re-weighted by *vehicle counts*, not trips: TBD.
- **Visual LOD** couples to `05` (mesh/rig LODs per tier).
- **Determinism**: per-agent RNG seeded from `(worldSeed, spawnIndex)`; sim step fixed.
- **Streaming**: network sub-graphs load with World Gen chunks. Proposal pending the Architect (`06`): 256 m chunks, halo at least 48 m, stable int64 edge and junction ids. An agent crossing into an unloaded chunk is frozen or converted to T3. A boundary-crossing edge uses the same id in both chunks.

## 9. Data structures (proposal)
```
Agent { id, classId, personaId, state: {edge, s, y, v, ψ, vlat}, route[], tier, rng, flags }
Edge  { id, centerline[], roadClass, speedLimit, surface, agentsSorted[],
        nominalLaneCount, widthOverride, alley_src, allowedClasses[] }
Junction { id, polygon, connectors[], conflicts[], control, claims[] }
Obstacle { kind, polygon, clearanceM }
Poi { edge, s, side }
```
`id` on edges and junctions is int64. `widthL` / `widthR` and `widthL_src` / `widthR_src` live on the edge class, not as a profile along `s`. There is no `targetSpeed`. `control` uses `uncontrolled` instead of `none`. MRT-6 viaduct and piers are `Obstacle` polygons; `clearanceM` stays empty until hand-authored. [S55] does not provide it.

## 10. Calibration & metrics (what we check, from sources)
- Mean speed per road class vs [S40,S42,S44]; speed ratio with/without rickshaws (11 vs 20 km/h [S44], −25 % speed / −30 % throughput [S45]).
- NMV share ≈ 20 % on busy mixed roads [S45]; weaving rate qualitatively matches [S49].
- Junction delay: uncontrolled/police-managed junction average delay should be "very high" (LOS F) as reported in the Uttara case, and channelisation should reduce it [S48] (so World Gen's channelised junction variants matter).
- Gridlock frequency & recovery time (own metric).
- CPU time per tier; agents/frame.

## 11. Debug tooling
Overlay of edges/corridors/occupancy stripes, agent claims at junctions, persona colours, LOD tier colours, flow/density plots; deterministic scenario replays.

## 12. Milestones
Internal build order only. [`PROJECT_ROADMAP.md`](../../PROJECT_ROADMAP.md) is the plan of record: Milestone 2 is one drivable vehicle and does not include traffic AI; traffic, rickshaws, and CNGs are Milestone 3; police response is Milestone 4. The T-M2 / T-M3 / T-M4 labels below do not move those outcomes earlier than the roadmap.

1. **T-M2**: ambient traffic on one road with 2–3 classes (IDM + simple lateral); player CNG interacts; no junction logic.
2. **T-M3**: junction negotiation, police controllers, bus stops, persona set, T1 LOD.
3. **T-M4**: full density LOD with streaming, emergency vehicles, calibration pass.
