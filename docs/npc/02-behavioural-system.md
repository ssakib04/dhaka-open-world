# 02 — Behavioural system (Godot-aligned)

**Status:** Draft v0.3 (Architect rulings folded in). Tags: **[A]** Architect docs, **[Architect ruling]**, **[P]** still-unconfirmed proposal, **[Q]** still open.

## 1. Approach

Two layers [P]:

1. **Activity selection: utility AI.** Candidate activities are scored from role, schedule, needs, local attractions, weather, crowd pressure and interrupts. Hysteresis prevents flicker.
2. **Activity execution: compact task graphs** (a small data-driven action list / behaviour tree evaluated by a library VM). Tasks are reusable: `GoTo`, `Wait`, `Face`, `BrowseStall`, `CrossCarriageway`, `WaitAtStand`, `Adda`, `Vend`, `Queue`, `Shelter`, `Watch`, `Flee`.

Schedules **bias** utility; they do not puppet agents. All of this is logic in `dow_npc_logic` (no Godot behaviour-tree dependency) [P], with tables as JSON [A: ADR-005].

## 2. What runs on which tier [P, tiers from A: ADR-006]

| Capability | Statistical | Lite | Animated | Full |
|---|---|---|---|---|
| Personal state | none (slot function) | SoA row | SoA row + gait, group | SoA row + schedule, needs, memory |
| Activity selection | none (segment mix) | none; inherits one intent (`Walk`) from its route | thin utility at ~5 Hz, staggered | full utility up to ~10 Hz |
| Task graph | none | `GoTo` only | subset (`GoTo`, `WaitAtStand`, `CrossCarriageway`, `BrowseStall`, `Adda`, `Shelter`) | all, incl. interrupts, interactions |
| Crossing | counted as flow over a crossing | only at RoadGraph `crossings` (zebra/signal) or streamed with an Animated leader | gap acceptance, informal crossing | gap acceptance, weaving, near-miss reactions |
| Groups | none | follows a route as a loose group | leader/follower | leader/follower + conversation beats |
| Perception | none | none (may be woken by a radius event) | cheap (events + range) | sight, hearing, memory, witness |
| Player interaction | none | none | bump/avoid | `Interact`, bark, hail, police questioning |

Promotion from Lite to Animated is how a loiterer at a tea stall appears **in a slot** the player can approach; Lite agents cannot hold a slot, so slots are filled by Animated/Full agents and occupancy of far stalls is represented by a count only [P].

## 3. Utility model [P]

```
score(k) = w_role(k)*role_affinity + w_sched(k)*schedule_fit(clock, anchors)
         + w_need(k)*need_match   + w_poi(k)*local_attraction
         + w_weather*shelter_or_exposure + w_social*group_fit
         + w_interrupt*threat_or_player - busy_penalty - switch_hysteresis
```

Weights are data in per-archetype tables. A minimum margin is required to switch. Interrupts (flee, watch, recede) use a high interrupt weight and a short cooldown.

## 4. Clock and weather inputs

Schedules need a clock. **[Architect ruling 7]** Gameplay owns the world clock as read-only `IWorldClock`; the Architect defines the header in `libs/dow_core`. In M2 the clock is **time of day only**. The adapter injects `IWorldClock` into the library so engine-free tests can stub it (and stay deterministic [A: seeds explicit]).

**Weather is still [Q]:** the ruling covers time of day only in M2. No weather owner or signal is defined. Until one exists, weather terms in utility score 0.

Player-facing reactions read **`IPlayerState`** (read-only; Gameplay-owned; header in `libs/dow_core`) [Architect ruling 7].

City clocks (design intent, data-driven, not content in the contract):

| Clock | Effect |
|---|---|
| Weekday morning peak | commuters and students flow toward offices, campuses, coaching centres, bus and rickshaw stands |
| Midday | shoppers and vendors at full presence; tea-stall turnover |
| Evening peak | reverse commute, denser markets, adda at tea stalls |
| Night | sharp drop; residual loiter and shift workers; arterial remainder |
| Friday midday | pulses around gathering POIs; treated as ambient flow toward/away from places, not caricatured ritual |
| Rain | shelter utility up, gait slower |

M2 scope: a single morning-to-evening day curve is enough [P].

## 5. Archetypes (v1 cast)

Each is a row in an archetype table (speeds, avoidance radius, haste, gap threshold, schedule template, presentation tags, utility weights). Representation is specific and respectful: dress, gait and destinations carry the flavour; poverty, gender and informal work are not punchlines.

### 5.1 Commuters
Purposeful, on a clock; prefer sidewalks and formal crossings when they work, step into the carriageway when the footway is blocked or slow; wait at bus/CNG/rickshaw stands. Bulk of peak-hour Statistical/Lite streams.

### 5.2 Street vendors
Occupy a pitch (fixed stall, cart, spread) and hold space: a soft obstacle and a POI. A WorldTile `props` entry of type `stall` [A: INTEGRATION §3.2] is the natural pitch anchor; a vendor binds to a stall prop, so a stall without a vendor is just scenery [P]. Always Animated/Full when near; far vendors are implied by the stall prop and a count.

### 5.3 Students
Looser groups, more stopping, more mid-block crossing in packs, haste before class anchors; group is first-class (leader holds the destination). Zones such as campus/school need a land-use or POI hook. **[Architect ruling 5]** `school` is an intended `kind` in the requested `poi` registry. Until the layer exists, `landuse.kind` (current set `market|residential|park|water|...`) is the stopgap [A data].

### 5.4 Rickshaw pullers
**[Architect ruling 8]** Vehicle and Traffic owns the vehicle and its **driver entity**. NPC supplies the human behaviour layer through a **driver-behaviour interface**. This covers rickshaw pullers. NPC still must not call vehicle physics or `set_control` [A: ARCH §5].

Passenger boarding uses `IVehicle::request_enter(agent, Seat)` [A]. **`Seat` is shared and defined by the Architect in `libs/dow_core` as `Driver`, `FrontPassenger`, `Rear[n]`; this role does not redefine it** [Architect ruling 2]. A puller binds with `Seat::Driver`.

The driver-behaviour interface itself is still [P] — see the sketch in [05](05-pedestrian-vehicle-interaction.md) §7. Until Vehicle agrees that surface, M2 pullers are idle-at-stand / tea / rest behaviour plus a bound driver entity; in-service pulling is Traffic's motion with NPC behaviour layered on when the interface exists.

Stand occupancy still uses the `rickshaw_stand` POI kind where present, and the requested `poi` kind registry (tea stalls etc.) once the tile-layer `contract-request` is accepted [Architect ruling 5].

### 5.5 Shoppers
Stop-start movement; market and shop-front use; frequent informal crossing between the two sides of a shopping street. Utility rises near active vendor POIs. `mixed_zones.kind = market` and `landuse.kind = market` are the data hooks [A].

### 5.6 Tea-stall loiterers (adda)
Sit or stand at a tea stall, talk, watch the road. This is a strong "Dhaka" read. **[Architect ruling 5]** A `poi` point layer with a `kind` registry (including `tea_stall`, `school`, and others) is requested via `contract-request` (drafted, not filed); the Architect is leaving room in the tile schema. Until that layer exists, `props.type=stall` with a `variant` such as `tea` is the stopgap [P]. Loiter `slots` (position + facing) remain a [P] field on that kind.

### 5.7 Later candidates (not v1)
Office-gate security, rubbish collectors, porters, construction workers, household errand walkers. Each needs data and a sensitivity pass. Street-children roles are out unless design leadership commissions a careful treatment.

## 6. Ambient activity catalog (v1) [P]

| Activity | Typical archetypes | Min tier |
|---|---|---|
| `Traverse` | all mobile | Lite |
| `CrossCarriageway` | all mobile | Lite (annotated crossing) / Animated (informal) |
| `WaitAtStand` | commuters, students, pullers | Animated |
| `BrowseStall` | shoppers | Animated |
| `Vend` | vendors | Animated |
| `Adda` | loiterers, some commuters/students | Animated |
| `Queue` | many | Animated |
| `Shelter` | all | Animated |
| `Watch` | loiterers, vendors | Animated |
| `Chat` | students, loiterers | Full (talk cycle) |
| `Rest` | pullers, vendors | Animated |
| `Flee` / `Recede` | all | Animated |
| `FollowGroup` | students | Animated |
| `HailVehicle` | commuters, students, shoppers | Full (post-M2; needs Traffic contract) |

## 7. Mapping to the external contract [A + P]

The outside world talks to an NPC only through `INpc::push_intent(NpcIntent)` with `IntentKind {Walk, Wait, Cross, Flee, EnterVehicle, Interact, Idle}` [A]. Internal activities map as follows [P]:

| Internal activity | External intent equivalent |
|---|---|
| `Traverse`, `FollowGroup` | `Walk` |
| `WaitAtStand`, `Queue`, `Shelter`, `Watch`, `Vend`, `Rest`, `Adda` | `Wait` or `Idle` |
| `CrossCarriageway` | `Cross` |
| `Flee`, `Recede` | `Flee` |
| boarding a vehicle | `EnterVehicle` (target = vehicle id; executed through `IVehicle::request_enter`) |
| bark, hail, chat with player | `Interact` |

Mission/Gameplay scripts NPCs via `push_intent` and spawn them through the proposed `INpcFactory` ([01](01-npc-architecture.md) §9.2) [P, invited by Architect ruling 2]; `set_scripted(true)` excludes the NPC from crowd recycling [A]. A scripted NPC is held at Animated or Full when near the player and is exempt from despawn [P]. `NpcState` returns pos, velocity, activity, `health01` [A]; the proposed `NpcActivity` enum is in [01](01-npc-architecture.md) §9.2 [P].

## 8. Groups and interruption [P]

A group is a small record (leader id, formation radius, shared destination). Members are biased to stay. If a leader is promoted, members try to follow within budget. Interrupts preempt the graph; recovery returns to utility, not blindly to the old task.

## 9. Data assets [P]

Per archetype: affinity table, speeds (`speed_mps`), avoidance radius, haste, `gap_threshold_s`, schedule templates, presentation tags. Per activity: weights, minimum tier, task graph. Stored as JSON with `schema_version` under `libs/dow_npc_logic/data/`; schemas belong in `data/schemas/**`, which the Architect owns [A], so schema PRs go to them.

## 10. Answered vs open

Answered: tiers, intent kinds, scripting hook, spawn rule, data style; `IWorldClock` / `IPlayerState` owners [Architect ruling 7]; `Seat` in `dow_core` [ruling 2]; puller ownership split [ruling 8]; POI registry requested [ruling 5]; invitation to propose `INpcFactory` / `NpcActivity` / `CrowdBudget` [ruling 2].
Open: weather [Q]; loiter-slot fields on `tea_stall` [P]; the driver-behaviour C++ surface [P]; `INpcFactory` / `NpcActivity` / `CrowdBudget` still [P] until the PR is reviewed; whether Lite may ever hold a stall slot (default: no) [Q].
