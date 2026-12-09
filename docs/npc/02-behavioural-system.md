# Behavioural system specification

**Status:** Draft v0.1 — engine-agnostic  
**Related:** [architecture](01-npc-architecture.md), [navigation](03-pedestrian-navigation.md), [perception](06-perception-model.md)

## 1. Approach

Two layers, with a clean split:

1. **Activity selection** uses **utility AI**. Each candidate activity scores against the agent's role, schedule, needs, local attractions, weather, crowd pressure, and interruptions (danger, player, police). The highest score wins, with hysteresis so agents do not flicker.
2. **Activity execution** uses a short **task graph** (a compact behaviour tree or a data-driven action list). Tasks are reusable: `GoTo`, `Wait`, `Face`, `BrowseStall`, `HailVehicle`, `CrossCarriageway`, `SitAdda`, `Vend`, `Queue`, `Flee`, `Watch`.

Why this split: utility handles the messy, context-heavy life of a city (it started raining; the bus is full; a crash just happened) without a giant tree. Task graphs stay authored, testable, and easy to LOD-strip. A Simulated agent may run the same activity with a thinner graph; a Proxy may only keep the `GoTo` vector.

Schedules **bias** utility; they do not puppet the agent. A commuter scheduled to be at work may still shelter under a shop awning in a downpour, or stop at a tea stall if a need and a nearby POI line up.

## 2. Utility model

For agent *a* and activity *k*:

```
score(k) = w_role(k) * role_affinity
         + w_sched(k) * schedule_fit(time, anchors)
         + w_need(k)  * need_match
         + w_poi(k)   * local_attraction
         + w_weather  * shelter_or_exposure
         + w_social   * group_or_crowd_fit
         + w_interrupt * threat_or_player
         − busy_penalty − hysteresis_if_switching
```

Weights live in role data, not code. Scores are normalized; a minimum threshold is required to switch. Interrupts (flee, take cover, attend to a shout) use a high interrupt weight and a short cooldown.

Utility runs on Hero every frame (or at a high rate) and on Simulated agents inside the think budget. Proxies do not run utility; they inherit a heading or a canned path from the director.

## 3. Daily schedules

A schedule is a set of **anchors**: time windows with a preferred activity family and a preferred zone or POI type.

City-wide clocks that all roles can feel, without turning religion or class into a joke:

| Clock | Effect |
|-------|--------|
| Weekday morning peak | Commuter and student flow toward offices, campuses, coaching centres, bus and rickshaw stands |
| Midday | Shoppers, vendors at full presence, tea-stall turnover, some homeward school traffic |
| Late afternoon / evening peak | Reverse commute, denser markets, adda at tea stalls, roadside iftar seasonally later |
| Night | Sharp drop in most zones; residual loiter and shift workers; some arterial remaining flow |
| Friday midday | Different load around prayer-time gathering points; roads and footways pulse before and after. Treat as **ambient crowd flow toward/away from designated POIs**, not as caricatured ritual performance. |
| Weather | Rain raises shelter utility and slows gaits; deep water (if World Gen marks it) reroutes |

Anchors are data. World Gen can tag districts with different curves (a business district vs an old-city market vs a residential para).

Needs that schedules feed: **haste** (late for an anchor), **hunger/tea**, **social**, **shelter**, **fatigue**, **caution**. Needs change slowly except under interrupts.

## 4. Behavioural archetypes (v1 cast)

v1 ships the six roles below as first-class, data-driven archetypes. Additional roles can be added as tables without new code, provided they reuse the same task vocabulary.

Representation should be specific and respectful: dress, gait, and destinations carry the flavour; poverty, gender, and informal work are not punchlines and are not reduced to a single prop.

### 4.1 Commuters

- **Intent:** Get from home-like zones to work-like zones and back, on a clock.
- **Motion:** Purposeful, higher haste at peaks, prefer clearer sidewalks and formal crossings when they exist, but will step into the carriageway when the footway is blocked or slow. Phone-walking and bag/briefcase props are presentation, not AI.
- **Activities:** Traverse, wait at a bus/CNG/rickshaw stand, hail, queue, brief tea, check a shop front, shelter in rain.
- **Groups:** Usually solo or pairs. Form crossing clusters opportunistically.
- **LOD note:** At Proxy/Flow, they are the bulk of peak-hour arterial streams.

### 4.2 Street vendors

- **Intent:** Occupy a pitch (fixed stall, mobile cart, or sidewalk spread) and sell.
- **Motion:** Mostly stationary or a slow patrol of a few metres. A subset are walkers (hair-clip trays, seasonal fruit). They **hold space**: a vendor is a soft obstacle and a POI, not just a walker.
- **Activities:** Set up / pack down by schedule, call (audio hook at Hero/Simulated), serve a shopper, watch the street, relocate if pushed by traffic or police-pressure events (keep this light and systemic, not a stereotype loop).
- **Interaction:** Shoppers and loiterers anchor on vendor POIs. Pedestrian navigation must path *around* pitches and along residual lanes.
- **Ownership:** The stall or cart as a world object is likely World Gen or a prop system; the person and their occupancy of the pitch are NPC.

### 4.3 Students

- **Intent:** Move between home, institutions, coaching centres, and cheap food; linger in groups.
- **Motion:** Looser formations, more stopping, more mid-block crossing in packs, lower haste except before a class anchor.
- **Activities:** Walk in a group (a simple formation or shared destination), stand outside a campus or shop, eat, look at phones, catch a rickshaw together.
- **Groups:** First-class. A leader holds the destination; members stay in a radius or they split and rejoin. Crossing is often collective — one gap, many bodies.
- **Care:** Do not default "student" to one class or dress; role data should vary by zone (university, school, coaching).

### 4.4 Rickshaw pullers

- **Intent:** Earn fares. Idle at stands, cruise slowly for hails, take a passenger along a short urban path, rest and take tea between jobs.
- **Split of ownership (proposal):**
  - **NPC / Behaviour** owns: idle and hunt decisions, fare-seek utility, tea/rest, reaction to player, pedestrian-like behaviour when off the seat, and the *request* to enter service.
  - **Vehicle/Traffic** owns: the rickshaw as a vehicle, pathing in mixed traffic, passenger attach points, collision, and motion.
- **Activities:** Wait at a stand POI, slow troll along an edge lane, accept a hail (from a pedestrian or the player, once Traffic exposes the API), cycle a route, dismount/rest, drink tea.
- **This is a joint interface, not a solo NPC feature.** See [pedestrian–vehicle](05-pedestrian-vehicle-interaction.md) and [dependencies](08-dependencies-interfaces.md). Until Traffic agrees, treat in-service pulling as a stub: the person can idle, tea, and walk a bike (if we have that presentation) but must not invent a second vehicle simulator.

### 4.5 Shoppers

- **Intent:** Move through retail streets and kitchen markets, browse, bag goods, go home or to the next cluster of stalls.
- **Motion:** Stop-start, more sidewalk and market-aisle use, comfortable in dense crowds, frequent informal crossing between two sides of a shopping street.
- **Activities:** Browse (face a stall, short wait), bargain as a short authored beat at Hero only, carry (gait change), follow a market circuit, rest at tea.
- **Relation to vendors:** Shopper utility rises near active vendor POIs. Markets should look like a dance between these two roles, not a warehouse of wanderers.

### 4.6 Tea-stall loiterers (adda)

- **Intent:** Be there. Sit or stand at a tea stall, talk, watch the road, come and go on a slow cycle.
- **Motion:** Low; most of the value is occupancy and small gestures at Hero/Simulated. Arrivals and departures keep the stall alive.
- **Activities:** Approach a tea-stall POI, queue or order (abstracted), sit/stand in marked loiter slots, chat (ambient audio / talk cycles, not generated dialogue in v1), watch traffic, leave when a schedule or a need wins, scatter under a strong threat event.
- **Why it matters:** This is one of the strongest "this is Dhaka" reads from a sidewalk. World Gen must author **loiter slots** and stall frontage, not just a point in space.

### 4.7 Later candidates (not v1 commitments)

Office-gate security, rubbish collectors / waste pickers, porters in wholesale markets, traffic-direction officers (see police doc), construction-site workers, household errand walkers. Add only with role data, POIs, and a sensitivity pass. Street children are **out of v1** unless design leadership explicitly commissions a careful treatment.

## 5. Ambient activity catalog (v1)

Each activity is a task graph plus a utility offer. Presentation (animation, props, audio) is LOD-gated.

| Activity | Typical roles | Notes |
|----------|---------------|-------|
| `Traverse` | All mobile | Default walk between anchors |
| `CrossCarriageway` | All mobile | First-class; see navigation doc |
| `WaitAtStand` | Commuters, students, pullers | Bus / CNG / rickshaw stand POIs |
| `HailVehicle` | Commuters, students, shoppers | Emits a request to Traffic; may fail |
| `BrowseStall` | Shoppers | Faces vendor frontage |
| `Vend` | Vendors | Hold pitch, periodic call |
| `Adda` | Loiterers, some commuters/students | Loiter slots at tea POIs |
| `Queue` | Many | Shop, stall, stand, prayer-adjacent overflow as crowd only |
| `Shelter` | All | Rain or harsh sun, awnings and arcades |
| `Watch` | Loiterers, vendors | Attention toward a stimulus (horn, near-miss, player) |
| `Chat` | Students, loiterers | Group talk cycle, Hero/Simulated |
| `Rest` | Pullers, vendors | Sit on haunches or bench if slots exist |
| `Flee` / `Recede` | All | Interrupt: move off danger, then recover |
| `FollowGroup` | Students, families later | Shared destination |

Festival, procession, and election-day crowds are hooks for a later milestone: the director swaps density tables and adds a corridor follow activity. Not v1.

## 6. Groups and interruption

**Groups.** A small group component holds a leader entity id, a formation radius, and a shared destination. Members' utility is biased to stay. If the leader promotes to Hero, members should try to as well, within budget.

**Interrupts.** Threat and player events can preempt the current graph. Recovery returns to utility (not blindly to the old task). After a near-miss, a short `Watch` or `Recede` plays, then the schedule resumes.

**Player.** v1 interactions: bump / excuse, stare or ignore (caution vs haste), recede if the player's vehicle is aggressive, greet or mutter at Hero, hail if the player is in a service vehicle later. Longer conversations are out of scope until a dialogue owner exists.

## 7. Data assets

Per role: affinity table, default gait and speeds, avoidance radius and yielding rank, schedule templates, clothing/presentation tags (for an art pipeline), gap-acceptance modifiers.

Per activity: utility weights, allowed LOD tiers, task graph asset, animation/audio tags.

None of this should be compiled into systems if it can be a table.

## 8. Open questions

- Who owns time-of-day and weather signals?
- How far may we go in representing prayer-time flows, gendered use of space, or informal policing of vendors, without harm? Recommendation: ambient and optional, reviewed, never comic relief.
- Dialogue system: any v1 bark budget?
- Are rickshaw *passengers* (not pullers) just commuters with a "in-vehicle" state owned by Traffic?

