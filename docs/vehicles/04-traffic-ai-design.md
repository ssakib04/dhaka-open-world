# 04 — Traffic AI design

Engine-agnostic. Consumes a **lane/road graph from World Generation** (spec not yet defined — proposed requirements in `06`). All numeric behaviour parameters are **[TUNE]** unless tagged; real-world calibration targets are tagged with sources.

The first network is the opening area: Mirpur 10, Mirpur 11, Pallabi, and Agargaon ([ADR-0004](../../TECHNICAL_DECISIONS.md)). Traffic itself is Milestone 3, not Milestone 2 ([`PROJECT_ROADMAP.md`](../../PROJECT_ROADMAP.md)). Traffic is **left-hand**. The era is present-day Dhaka. The runtime is Godot 4.7.x pending S-0 [S56]. The graph this sim reads is `dow-road-graph/1.1` [S57]. Counts and the 1.0 ms budget below are the Architect's figures [S56], not measurements from this pack. The earlier ≤ 80 agents / ≤ 8 full physics / 2.0 ms proposals are withdrawn. Decision ticks are a separate ruling: 20 Hz, with poses interpolated (`02`, `06`).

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
The export this sim reads is schema `dow-road-graph/1.1` [S57]. It is World Gen's implemented contract, not an ADR. Field rules are in `06`. There is no `targetSpeed`; free speed is the class default in §4.

- `schema` and `schema_version` (`"1.1"`) are on the manifest and on every chunk.
- `widthL` / `widthR` are constant along an edge (usable carriageway, not lane width), with `widthL_src` / `widthR_src`. `width_override` replaces them for that edge when it is not null.
- `is_alley` is set only from `service=alley`, a tagged width ≤ 4.5 m, or `overlays/alley_edges.json`. Class-default widths do not set it. Where `is_alley` is true, allowed classes stay CNG, cycle rickshaw, and motorcycle until real class data exists.
- A signal on an inbound path attaches to the one downstream junction within 25 m (`control_src="inferred_from_signal_node"`). Otherwise it is an edge feature, a POI with `type=signal`. The node itself stays `kind=through`.
- `clearance_m` comes from OSM `maxheight`, with `clearance_src` and `clearance_verified`. Unverified values are not used for blocking.
- Chunks are 256 m with a 48 m halo. Clipped halo is documented and not implemented. A chunk over about 1 MB is a warning only.
Because lane tags are sparse, **lanes stay soft guidance**. Agents may use any offset inside `widthL` / `widthR`. MRT-6 viaduct and piers are hand-authored obstacle polygons.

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
Each agent holds `(s, y, ψ)` on its edge: `s` distance along centerline, `y` lateral offset, `ψ` heading error. Usable width is that edge's `widthL` / `widthR`, or `width_override` when set: carriageway width, constant along the edge. Bounds `[yL, yR]` are those constants, cut where a hand-authored obstacle polygon blocks the carriageway. Do not block on `clearance_m` when `clearance_verified` is false [S57].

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
Schema enum [S57]: `uncontrolled` (default), `give_way`, `stop`, `signal`, `police`, `roundabout`. `police` is never emitted from OSM; it stays reserved for a hand-authored overlay that does not exist yet. Hand-signal behaviour in the surveys is still [S50]. On the Mirpur 10 box, World Gen reports 5 OSM signal nodes: 2 attach to a downstream junction within 25 m, and 3 stay edge features because the only downstream junction within 25 m is a roundabout entry [S57]. Consumer proposal, awaiting World Gen's reply: keep `control=roundabout` on those three and treat the edge features as a stop line and a phased entry (`06`).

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
- **Alleys**: `is_alley` only from `service=alley`, a tagged width ≤ 4.5 m, or `overlays/alley_edges.json` [S57]. The earlier `alley_src: heuristic` wording is withdrawn. The Mirpur 10 box has 0 alleys under that rule (World Gen-reported for that box). Where the flag is true, allowed classes are CNG, cycle rickshaw, and motorcycle until real class data exists. Class `v0` for a slow street stays the §4 band (5–12 km/h, **[TUNE]**).
- **Emergency vehicles**: siren radius 60 m; others reduce speed and shift lateral by up to 1 m with 70 % probability, some ignore.
- **Breakdowns/stalls**: 1–3 per km of busy arterial per hour [TUNE] to create obstacles (leguna stalls reported [S30]).
- **Monsoon waterlogging**: lowers v0 and increases stalls; needs `surfaceCondition` from World Gen/weather.
- **BRT corridor**: out of scope for the present-day opening area. `bus_brt` stays a deferred catalog entry (`01`). The lane widths in [S19] remain a reference profile only. No BRT platoon or dedicated-lane graph is part of this network.

## 8. Density & LOD optimisation
Architect's budget [S56], not a measurement, and not yet ratified by QA/Perf. Target machine: fanless MacBook Air M2, 8 GB unified RAM, 30 fps, 1280×720 internal, frame 33.3 ms. Traffic logic ≤ **1.0 ms** for **60** simulated vehicles, of which ≤ 12 have a full mesh and ≤ **4** are full physics. Far vehicles are kinematic lane-following. Godot physics for the full-physics tier; Jolt maturity in 4.7 is **[unverified]**. The earlier 2.0 ms / 80-agent / 8-physics table is withdrawn. Radii in metres are not in that budget row, so none are stated here.

**Architect ruling, to land in the next `feature/architecture` docs commit (SHA to follow).** Engine physics is 60 Hz with `max_physics_steps_per_frame` 4, set by Gameplay in `project.godot`. Engine-free traffic decision logic is fixed at 20 Hz, and poses are interpolated. `libs/dow_traffic_logic` takes `dt` explicitly. If 60 Hz vehicle physics blows the logic budget at S-0, the near vehicles keep 60 Hz and the rest go kinematic at 20 Hz. Proposed; S-0 verifies.

`VehicleLod` is three values [S56]. ADR-006's four crowd tiers (Statistical, Lite, Animated, Full) are the pedestrian enum, not a fourth vehicle tier. That split is recorded in `06`.

| `VehicleLod` | Behaviour | Cap inside the 60 |
|---|---|---|
| `FullPhysics` | Godot physics body and tyres (`02`), near the player | ≤ 4 |
| `Simplified` | Full mesh, not a full physics body | within the ≤ 12 full-mesh cap, together with `FullPhysics` |
| `Kinematic` | Lane-following pose. Traffic does not write physics internals | the rest of the 60 |

- **Promotion/demotion**: moves among `Kinematic`, `Simplified`, and `FullPhysics`. The distance bands are not in the Architect's traffic-budget row [S56], so the earlier T0–T3 radii are withdrawn rather than reused. Demotion keeps `(edge, s, y, speed, class, persona, route)`. Leaving `FullPhysics` must not leave a velocity jump; the blend time is still **[TUNE]** and unnamed by the Architect.
- **Spawn/despawn**: ambient vehicles are spawned only by Traffic [S56]. The earlier despawn-at-300 m figure is withdrawn. The Architect's view distance is 300 m for the dense core and 600 m for low-detail tiles, with impostors beyond 120 m [S56]. A despawn radius inside that is not stated, so none is added here. Density still comes from the calibration targets (mean speed, count), not from a free parameter.
- **Density control**: edges in the peak-hour state accept more agents at lower `v0`; use a **fundamental-diagram** curve `q(ρ)` per road class to cap agents per edge (jam density ≈ 150–200 veh/km/lane for cars, higher for mixed small vehicles [EST]; to be checked against studies, e.g. peak directional flow of 2 676 veh/h on one corridor [S46]).
- **Mixed-class weights**: seed from trip shares (walking excluded): rickshaw 30.1, motorcycle 9.5, bus 9.2, CNG 6.1, car 6, leguna 1.5 [S43] — then adjust per road class (e.g., highways exclude rickshaws), per time of day. Must be re-weighted by *vehicle counts*, not trips: TBD.
- **Visual LOD** couples to `05` (mesh/rig LODs per tier).
- **Determinism**: per-agent RNG seeded from `(worldSeed, spawnIndex)`; sim step fixed.
- **Streaming**: 256 m chunks, 48 m halo, stable int64 ids [S57]. An agent that enters an unloaded chunk is frozen or dropped to `Kinematic` data with no body. A boundary-crossing edge keeps one id. Clipped halo is documented and not implemented. A chunk file over about 1 MB is a warning only.

## 9. Data structures (proposal)
```
Agent { id, classId, personaId, state: {edge, s, y, v, ψ, vlat}, route[], tier, rng, flags }
Edge  { id, widthL, widthR, widthL_src, widthR_src, width_override,
        is_alley, alley_src, speed_limit_kph, clearance_m, clearance_src, clearance_verified }
Junction { id, control, control_src, signal_approaches[] }
Poi { type, edge, s_m, side }
```
Names match schema 1.1 [S57]. There is no `targetSpeed`. `control=uncontrolled` is the default. A signal that does not attach is `Poi.type=signal`, not a change to junction `control`. Unverified `clearance_m` is kept and not used for blocking. Restrictions with `conflicts_with_oneway` stay data and are not applied.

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
