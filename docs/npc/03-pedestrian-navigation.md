# Pedestrian navigation

**Status:** Draft v0.1 — engine-agnostic  
**Related:** [crowd LOD](04-crowd-simulation-lod.md), [pedestrian–vehicle](05-pedestrian-vehicle-interaction.md), [dependencies](08-dependencies-interfaces.md)

## 1. Premise

A Dhaka street is not a sidewalk-plus-zebra model with rare jaywalking. Footways are often narrow, broken, parked-on, or occupied by stalls. People walk in the carriageway as a normal choice. Mid-block crossing is routine. Markets are dense aisles, not open plazas. Navigation has to treat all of that as the default grammar, not as special cases on top of a Western traffic-rule base.

## 2. Layered map (what we query)

Navigation reads **three layers**, all expected from World Generation (see data contracts in the dependencies doc). If a layer is missing, the system must degrade, not assume a clean grid.

| Layer | What it is | Who uses it |
|-------|------------|-------------|
| **Footway graph** | Polylines / corridors for sidewalks, medians, market aisles, alley walkways, building frontage strips. Nodes at corners, crossings, stand entries, stall gaps. Cost attributes: width, blockage, quality, weather. | Preferred global paths for almost all roles |
| **Walkable mesh** | A continuous walkable surface for yards, compounds, parks, open market floors, mosque courtyards, station forecourts. | Short paths off the graph, local repair, crowd fill |
| **Carriageway field** | Road surface plus a *pedestrian cost*, lane direction, speed of motor traffic, and entry/exit edges from the footway graph. Not a ban. | Informal walking, overflow when footways are blocked, mid-block crossing, vendor spillover |

Optional but high-value annotations on those layers:

- **Crossing opportunities:** formal zebra / signal (rare, still honour them), intersection scramble, mid-block preferred seams (where people already cross), refuge islands.
- **Blockage:** parked vehicles, vendor pitches, construction, standing water. Dynamic blockage should be writeable at runtime (a stall sets up; a car parks).
- **Loiter slots and queues:** points and short rails at tea stalls, stands, shop fronts.
- **Banned or discouraged areas:** rail beds, construction interiors, unless a role is allowed.

## 3. Path planning

**Global.** Prefer the footway graph. A path request returns a corridor: a sequence of graph edges, optional mesh traverses, and zero or more **carriageway segments** (walk-along or cross). Cost is a sum of distance, surface quality, crowd congestion, traffic danger, and role bias.

Role bias examples:

- Commuters pay more for danger but will accept carriageway when the footway is slow or blocked.
- Shoppers and vendors stay on market aisles and frontage unless crossing.
- Students accept tighter gaps and more mid-block crosses, especially in groups.
- Anyone in heavy rain pays extra for uncovered segments if a sheltered alternative exists.

**Local.** Steering and avoidance sit on top of the corridor: neighbour separation, obstacle skirts, and temporary deviation onto the carriageway when a blockage appears mid-walk. Local repair should not replan the whole path unless the corridor is truly broken.

**Planner budget.** Path requests are pooled. Heroes get priority; Simulated agents reuse paths and replan less often; Proxies follow canned streams or a flow field and only snap to a graph edge.

The concrete planner (A* on the graph, funnel on the mesh, hierarchical) is an implementation choice. The **query interface** is the contract: `FindPedPath(from, to, role, flags) -> corridor`.

## 4. Informal crossing and jaywalking

Crossing is a first-class activity (`CrossCarriageway`), not a sneak off the navmesh.

### 4.1 When an agent decides to cross

Utility or the path itself proposes a cross at:

- A formal crossing, if one is on the way and not too far out of path.
- An intersection, often as a stream or a pack, including a diagonal scramble if traffic is slow or stopped.
- A **mid-block seam** annotated by World Gen, or a dynamic choice when the destination is across the street and a gap is acceptable.

"Jaywalking" here simply means a crossing that is not at a formal facility. It is **common and expected**.

### 4.2 Gap acceptance

Before committing, the agent samples oncoming vehicles (Traffic API) and computes a **gap-acceptance** score:

```
accept if min_arrival_time > role.gap_threshold * haste_modifier * group_modifier
                         / weather_caution
```

- Thresholds are role data (students and hurried commuters accept tighter gaps; loiterers and agents with children-later would be conservative).
- A **pack** uses the leader's decision; followers cross in the same window.
- If the gap closes mid-crossing, the agent can **hurry**, **stop on a refuge**, or **retreat** if still near the origin kerb. They should not freeze in a live lane as the default.
- Near-misses emit a perception event (horn, startle) and a short behavioural interrupt. They should be possible; they should not be a slapstick mill.

### 4.3 Crossing styles

| Style | Look | Use |
|-------|------|-----|
| Formal / queued | Wait, then walk a marked or implied line | Where World Gen marks a crossing and traffic yields or is stopped |
| Stream | A ribbon of people in a slow gap, weaving | Typical arterial at peak, cars still rolling |
| Dart | One or two people, short tight gap | Mid-block, low-to-medium traffic |
| Pack | Students or a cluster, one decision, many bodies | Outside campuses, markets, bus stands |
| Weave-through | Step between near-stationary or crawling vehicles | Jam or dense mixed traffic; see vehicle interaction doc |

Agents do not teleport across. Crossing has a committed state so Traffic can *see* a claimed corridor (a cheap occupancy or intent field) and react.

## 5. Dense market crowds

Markets (kitchen markets, sidewalk bazaars, New-Market-like fabrics halls if present) need a different local regime:

- **Aisles** are narrow graph corridors between stall footprints. Vendors occupy pitches; they are obstacles with a **service front** where shoppers may stop.
- **Avoidance** tightens: smaller radii, more tolerance for brushing, slower desired speeds, less overtaking.
- **No carriageway overflow** inside a market hall; overflow is back to the adjacent street graph.
- **Density caps.** If a tile exceeds a comfort density, the director slows inbound spawn and raises aisle costs so paths walk around.
- **LOD.** Markets near the player should stay at Simulated/Hero enough to read as shoppers-and-vendors, not a particle slurry. Far markets can be Flow with a murmur bed.

Local avoidance algorithm options (implementation later): ORCA/RVO, a grid-based reciprocal field, or the engine's built-in crowd. The requirement is stable motion in tight aisles without explosion or deadlock at stalls.

## 6. Blocked sidewalks and everyday carriageway walking

When a footway edge is marked blocked or narrower than the agent's width, the planner may:

1. Switch to a parallel footway (other side, median) via a crossing, or
2. Insert a **walk-along-carriageway** segment on the edge lane, hugging the kerb, with higher danger cost and a tighter yield to vehicles.

This is how a blocked footpath in Motijheel or a Gulistan pitch should look: people in the road, not a queue waiting for a clear sidewalk that will never come.

Walk-along is not a crossing. It has its own gap rule (yield more, dart less) and should be visible to Traffic as slow kerb-side occupancy.

## 7. Locomotion

Desired speed comes from role, haste, density, weather, and gait (walk, hurry, shuffle with a load, shelter-run). Facing usually follows velocity; browsing and adda break that.

Avoidance priority is not purely mass: a loaded porter or a vendor pitch outranks a hurried solo walker; a vehicle outranks all pedestrians except where Traffic has agreed to yield (a committed pedestrian stream in a jam). Exact ranks are a shared table with Traffic.

Animation is presentation. The nav layer only outputs: velocity, heading, gait tag, and grounded pose constraints.

## 8. Failure and degradation

If World Gen ships only a walkable mesh and no footway graph, agents can still flood the mesh with higher carriageway cost painted where roads are. Quality will drop (less clean kerb following, worse market aisles). If there is no Traffic API, gap acceptance falls back to a static "danger by road class" cost and crossing becomes visually weaker. Both degradations should log as missing interfaces, not crash.

## 9. Open questions

- Exact schema and units of the sidewalk graph, mesh, and road network (World Gen).
- Are vendor pitches baked into the graph or dynamic obstacles?
- Do we get a signed-distance or cost field for standing water in monsoon?
- Maximum path length and whether long commutes are simulated end-to-end or handed off as "enter stream, exit near destination" (recommended for far agents).

