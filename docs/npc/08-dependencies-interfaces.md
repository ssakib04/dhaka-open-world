# Dependencies and interfaces

**Status:** Draft v0.1 — engine-agnostic  
**Audience:** World Generation, Vehicle/Traffic, Chief Architect, GTA-1

This is the shopping list NPC/Police need from other teams, plus what we will publish back. Names are contractual, not engine types. Until the Architect standardises an IDL or header style, treat these as the agreed *shapes*.

## 1. World Generation — data inputs

Without these, pedestrians can only wander a bare mesh (if one exists). Priority is ordered.

### 1.1 Required for a first vertical slice

| Asset | What we need | Why |
|-------|--------------|-----|
| **Footway / sidewalk graph** | Connected corridors with width, surface quality, blockage flags, and edge costs. Nodes at corners, stand entries, stall gaps, and crossing attachments. Units and a coordinate frame documented. | Preferred pedestrian paths |
| **Walkable mesh** | Continuous walkable surface (or a set of meshes with a merge rule) for off-graph space: yards, forecourts, market floors. A "not walkable" mask for interior-only or hazard areas. | Local path repair, plazas, compounds |
| **Road / carriageway layer** | Driveable polygons or a road graph we can cost as *pedestrian-walkable with danger*. Edge-of-kerb polylines for walk-along. Direction and class (arterial, lane, alley). | Informal walking and crossing |
| **Crossing annotations** | Formal crossings (if any), intersection nodes, mid-block seams, refuge islands. A seam can be a short transverse edge with a quality score. | First-class crossing |
| **Zones** | Polygons or tile tags: land use (business, residential, market, civic, campus, transport), plus ids we can key tables on. | Role mix and density |
| **Density maps / curves** | Per-zone (or per-tile) target density by time of day and day type, plus a cap. | Population director |
| **POIs** | See the catalog below. A point or a small volume, a type, open-hours if known, and a facing where it matters. | Schedules, adda, stands, vendors, police |

### 1.2 POI catalog (minimum types)

- Tea stall (with **loiter slots** and a frontage edge, not a single point)
- Vendor pitch / stall (footprint + service front)
- Rickshaw stand, CNG stand, bus stop
- Market aisle entry / market zone marker
- Campus or school gate
- Office / workplace cluster (can be coarse)
- Mosque / gathering point used only as **flow attractor** at published times (no requirement to animate ritual in v1)
- Police duty point (junction), station / outpost, detention drop
- Shelter (awning, arcade, underpass) for rain
- Optional later: construction gate, waste point, ferry/terminal, park bench rails

### 1.3 Strongly desired for slice 2

- Dynamic blockage hooks (or a runtime-writable cost) so a parked car or an opened stall can close a footway.
- Standing-water / monsoon cost if weather exists.
- Crowd-flow hints: major commute corridors, one-way pedestrian preferences if any.
- Indoor-or-door spawn pockets so we can birth and cull off-camera.
- Name / neighbourhood labels for debug and for district wanted.

### 1.4 Query interface we would like World Gen (or a runtime nav service) to own

```
FindPedPath(from, to, role_flags) -> Corridor
GetFootwayAt(position) -> edge | none
GetNearestCrossing(position, destination_hint) -> crossing | seam
QueryPoi(type, origin, radius) -> list
QueryZone(position) -> zone_id, land_use
GetDensityTarget(zone_id, clock) -> target, cap, role_mix
IsWalkable(position) -> bool
PaintBlockage(area, cost, lifetime)   // runtime
```

If World Gen only ships *assets* and a different team ships the *runtime nav service*, that split should be named by the Architect. NPC should not invent a second world format.

### 1.5 What we do not need World Gen to do

- Choose individual pedestrian paths at runtime.
- Simulate crowds.
- Author every tea drinker. Slots and type are enough; we fill them.

## 2. Vehicle / Traffic — runtime interfaces

### 2.1 We need to read

```
QueryVehicles(area) -> { id, class, pose, velocity, bounds, motion_state }
TimeToArrival(vehicle_id, point_or_corridor) -> seconds | none
SubscribeTrafficEvents(area) -> Horn, Brake, Crash, Approach
GetLaneOccupancy(link_or_area) -> coarse field   // optional but useful
```

### 2.2 We will publish

```
PedIntent { corridor, type: Cross | WalkAlong | Weave, priority, expiry }
HailRequest { stand_or_curb, passenger, destination_hint }
LaneBlockage { area, source: crowd | vendor | checkpoint }
CrowdPulse { recede | panic, area, strength }
```

### 2.3 Joint requests (police and service vehicles)

```
BackupVehicleRequest / Cancel
RoadblockRequest { link, tightness: Filter | Closed } / Cancel
PursuitRequest { target_handle } / Cancel
HailAssign { request_id, vehicle_id | rejected }
Board / Alight { passenger, vehicle_id }
```

### 2.4 Shared tables to agree

- Vehicle class list (bus, truck, car, CNG, rickshaw, bike, cart, player).
- Yield / priority between classes and a committed pedestrian stream.
- Creep-speed threshold below which weaving is allowed.
- Strike / near-miss event format and who owns the physical impulse.

### 2.5 Rickshaw ownership (proposal awaiting agreement)

NPC: puller behaviour, stands, hail intent, off-seat body.  
Traffic: chassis, mixed-traffic motion, passenger attach, collision.  
A `RickshawService` shared object binds the two. Do not dual-simulate.

## 3. Chief Architect — project interfaces

We cannot scaffold `/Source/NPC` or `/Source/Police` until these exist. Please publish:

1. **Engine and version**, plus the chosen crowd/ECS substrate (or "custom").
2. **Module / folder / naming conventions**, API visibility, and where public interfaces live.
3. **Tick and job model**: how we register systems, phases, and budgets; frame-time and memory budgets for NPCs.
4. **Clock, weather, and streaming:** who owns time of day, weather, world tile load/unload, and the event bus schema.
5. **Identity of the player** as a handle other systems can perceive (pose, stance, vehicle).
6. **Save / persist** policy for agents and for wanted state.
7. **UI hook** for wanted level (if any).
8. **Debug draw and logging** conventions.

Until then this design stays at logical modules and contracts.

## 4. What NPC / Police will publish to the rest of the project

- Wanted state (level, heat, last-known, confidence).
- Density / blockage fields for Traffic and for audio beds.
- Hero-agent interact prompts (when a player-facing activity exists).
- Detention requests / fail-flow triggers for a gameplay state machine (owner TBD).
- Metrics: live counts by tier, think-budget overflow, path-fail rate.

## 5. Missing or conflicting (current repo)

As of the read-only survey, the repository had no architecture docs, no World Gen schema, no Traffic API, and no conventions. There is therefore **no in-repo conflict** yet — only absence. If later Architect or World Gen documents contradict this draft (engine choice, nav ownership, wanted tone), this folder should be revised to follow those sources of truth, except where a depiction principle in the police doc would be violated; that would be escalated to GTA-1 rather than silently dropped.

