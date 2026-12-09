# 03 — Pedestrian navigation (Godot-aligned)

**Status:** Draft v0.3 (Architect rulings folded in). Tags: **[A]** Architect docs, **[Architect ruling]**, **[P]** still-unconfirmed proposal, **[Q]** still open.

## 1. Premise

In Dhaka the footway is often narrow, broken, occupied by stalls or parked vehicles; walking in the carriageway and crossing mid-block are normal. Navigation treats that as the default grammar. The Architect's own risk R7 says weak lane discipline and mixed modes are expected, and gives RoadGraph `mixed_zones` for it [A: ARCH §9, INTEGRATION §3.1].

## 2. Input data

**[Architect ruling 10]** The road-graph contract is **`dow-road-graph/1.1`**. The Architect's v0.1 (`road_graph.v0.schema.json` as published at `57b2845`) is **superseded**. The written 1.1 schema was not yet in the architecture docs this role read; the Architect said the rulings will land in a later `feature/architecture` commit (SHA pending). Until that schema file is readable, field-level references below follow **World Gen's 1.1 exporter** on `feature/world-generation` (read-only, last inspected this session) and will be reconciled when the official schema lands. NPC's `network` module should hide the field names behind one adapter so a schema tweak is local.

### 2.1 Road graph 1.1 — fields used for pedestrians (from World Gen's exporter; reconcile later)

World Gen's 1.1 export writes `schema: "dow-road-graph/1.1"`, directed int64 edge ids, 256 m chunks with a >= 48 m halo (edges keep a stable id across chunks), `drivingSide: "left"`, and ENU metres. Pedestrian-relevant fields observed in the exporter (not an exhaustive schema):

| Field (World Gen 1.1 exporter) | Use for pedestrians |
|---|---|
| Directed edges with `widthL` / `widthR` (and `_src`) | Carriageway half-widths; kerb-corridor offset |
| `footpath_l_m` / `footpath_r_m` / `footpath_src` | Per-side footway width when known (null/`unknown` if untagged) |
| Access tags including `foot` | Whether pedestrians are allowed on the edge |
| `is_alley` / `alley_src` | Tight mixed streets; walking in the carriageway more often |
| POIs snapped as `(edge, s, side)`, including type `crossing` and `level_crossing` | Formal / marked crossings attached to an edge |
| Signals, including pedestrian/crossing signals classified separately | Signal-crossing timing (see 05) |
| Overlay obstacles (polygons, optional clearance) | Blockage / avoid |
| Chunk + halo | Streaming: build `PedNetwork` for loaded chunks plus halo |

v0.1 concepts that may still appear in architecture prose (`mixed_zones`, `crossings[].kind = none`, `lanes[].allowed` including `"ped"`) are **not assumed** until they show up in the official 1.1 schema. If they survive, they are used as before.

### 2.2 World tiles and queries [A, plus ruling 5]

WorldTile (256 m) still provides `landuse`, `props` (including `stall`), and `pois` as of the docs at `57b2845`. `IWorldQuery`: `ground_z`, `raycast`, `tile_for`, `is_tile_loaded`, `nearest_road_edge`, `land_use`, `pois_near(kind, pos, radius)`. Reads are thread-safe, return `Unknown` for unloaded tiles and never block [A: INTEGRATION §3.7].

**[Architect ruling 5]** This role will file `contract-request` issues (drafted, **not filed**) to the Architect and World Gen for these **tile layers**, and the Architect is leaving room for them in the tile schema:

| Requested layer | Purpose |
|---|---|
| `sidewalk` line class | Explicit sidewalk / footway geometry beside roads, not only per-edge width attributes |
| `poi` point layer with a `kind` registry (`tea_stall`, `school`, and others) | Archetype anchors, adda slots, campus gates, police duty (kinds are a registry, not a closed enum in this doc) |
| Optional per-tile `density` grid | Population director targets, on top of any `density_hint` |

Until those layers ship, the director uses 1.1 footpath widths + derived kerb corridors, existing `props`/`pois`/`landuse`, and `ICrowdBudget` multipliers.

### 2.3 Still not specified [Q]

A pedestrian navmesh (who bakes it), standing water, and a runtime blockage-write API are not in the rulings. Stopgaps stay as in §3 and §7.

## 3. Pedestrian network (engine-free) [P]

The library builds a `PedNetwork` per loaded tile from RoadGraph data and keeps it in memory with a halo, using only `dow_roadgraph` types (no engine). It is **internal**: no new public contract.

Construction rules (prefer 1.1 fields; degrade if a field is absent):

1. **Corridor edges**: a `sidewalk` line from the requested tile layer, when present [Architect ruling 5]; else `footpath_l_m` / `footpath_r_m` when > 0; else kerb offsets from `widthL` / `widthR` (or half carriageway width) so a road without footway data still gets walkable kerb corridors with a higher danger cost.
2. **Crossing links**: transverse links at snapped crossing POIs `(edge, s, side)` from the 1.1 export, and at junction nodes. When the official 1.1 schema restores a `crossings[]` array, use that too.
3. **Informal seams** [P]: additional transverse candidate links at regular intervals (for example every 20-30 m) along road edges, flagged `informal`, with cost proportional to road class and speed. Real seams from data are preferred over generated ones.
4. **Open space**: market / terminal / lane-free polygons (`mixed_zones` if present in 1.1, else `landuse.kind = market` and similar) contribute areas where agents steer freely between entry nodes (see section 5).
5. **Cost attributes**: length, width, surface, danger (road class, speed), crowd penalty (updated by the director), sheltered flag (if data exists).

If no footway data exists at all, the network degrades to kerb corridors on every ped-allowed road. Degradation is logged `[dow.npc] WARNING` and counted in `dow_stat/npc/*`, never a crash [A: INTEGRATION §5].

## 4. Path planning

- **Global**: A* over `PedNetwork` (all tiers share it). `FindPath(from, to, archetype_flags) -> Corridor` is an internal library function [P]. Cost = distance + surface + danger*role + crowd + weather.
- **Role bias**: commuters pay more for danger but accept carriageway when the footway is slow or blocked; students accept tighter gaps; shoppers/vendors stay on market aisles and frontage; rain adds a penalty on unsheltered segments (if known).
- **Budget**: Statistical needs no path (segment flow). Lite follows a precomputed edge sequence (reused per route, cached per archetype/route). Animated replans rarely and only on blockage. Full may request fresh paths with a per-frame cap. All A* calls are pooled and capped per tick [P].
- **Long trips**: far agents are not walked end-to-end. They "enter" a stream and "exit" near the destination, or spawn at cull-safe tile edges on a route (no teleports in view) [P].
- **Streaming**: agents on a tile that unloads despawn or migrate; incoming tiles fill toward their density target. `IWorldQuery::is_tile_loaded` / `Unknown` is handled by pausing entities at the edge of loaded space [A behaviour of query, P handling].

## 5. Informal crossing and jaywalking

Crossing is a first-class activity (`IntentKind::Cross` externally [A]).

### 5.1 Decision
- Prefer a formal crossing (snapped crossing POI, or a zebra/signal/footbridge record if 1.1 keeps one) if it is not too far out of path.
- Otherwise use an `informal` seam: data-marked first, generated seams second.
- Gap acceptance (needs a Traffic query, see 05): `accept if time_to_arrival_s > gap_threshold_s * haste * group_modifier / weather_caution`. Thresholds are per-archetype data.
- Packs share the leader's decision. If the gap closes mid-crossing the agent hurries, stops on a refuge (if the data has one; contract does not [Q]) or retreats if near the origin kerb. No freezing in a live lane as default.

### 5.2 Crossing styles (design vocabulary) [P]
Formal/queued, stream, dart, pack, weave-through (Animated/Full only; see 05 §3).

### 5.3 Tier behaviour
Statistical: a flow count over the crossing. Lite: crosses only at annotated/snapped crossings or when streamed behind an Animated leader. Animated/Full: any seam with gap acceptance.

## 6. Dense markets [P]

Market regime applies in `mixed_zones.kind = market` or `landuse.kind = market`:
- Tighter avoidance radii, lower speeds, less overtaking.
- Vendor pitches (`props.type = stall`) are soft obstacles with a service front; paths route around them.
- No carriageway overflow inside the zone; overflow goes back to adjacent street edges.
- Comfort density cap per zone from the optional per-tile `density` grid when present [Architect ruling 5], else any `density_hint` and the `ICrowdBudget` per-zone multiplier; the director slows inbound spawn above the cap.
- Near the player a market is kept at Animated/Full as far as the 60/8 caps allow; beyond the caps it becomes Lite/Statistical flow with an audio bed (Audio module, via events).

With <= 68 Animated/Full agents anywhere, a market that reads as "full" depends on **placement** of those agents (near the camera, in the aisle) and on cheap Lite/Statistical fill beyond them. That is a design limit of the Architect's budget, not a bug.

## 7. Blocked footways and walking in the road [P]

When a corridor is blocked or narrower than the agent, the planner switches to the other side via a crossing, or inserts a walk-along segment on the carriageway kerb with higher danger cost and stricter yielding. Blockage data (stalls, parked cars) is not in the contract; the director can write blockage penalties to the `PedNetwork` internally (for example from `props.type = stall`). A runtime blockage interface from World Gen/Traffic is a [Q].

## 8. Local steering

- **Lite**: edge-follow with lateral lane offset and a cheap longitudinal separation using a per-edge ordered list. No pairwise search.
- **Animated/Full**: neighbour avoidance via a uniform spatial hash (cell about 2-3 m) in the library; reciprocal velocity obstacles or a simpler repulsion model. Deterministic iteration order.
- **Godot navigation** (`NavigationServer`/`NavigationAgent`) is optional for Animated/Full local avoidance in the adapter, decided at S-0 once its cost is measured. ARCHITECTURE §3 lists "Godot navigation (near)"; taken literally this would be engine code in the NPC path, so the library result is authoritative and Godot navigation is a helper [P]. [Q]: who bakes a navmesh and where (World Gen module vs NPC).

Output to the adapter per agent: ENU position, heading, speed, gait tag, grounded Z (from edge polyline interpolation; `IWorldQuery::ground_z` only for Full) [P].

## 9. Degradation

No footway data: kerb corridors. No Traffic query: static danger by road class and visually weaker crossings. No clock: neutral day. All logged and counted.

## 10. Answered vs open

Answered: coordinate frame, tile size, `IWorldQuery` methods and semantics; road-graph contract is **`dow-road-graph/1.1`** [Architect ruling 10]; sidewalk / `poi` registry / optional density grid are requested tile layers, with room in the tile schema [Architect ruling 5].
Open: official 1.1 field catalog pending the Architect's next architecture commit [Q]; refuge islands and blockage-write API [Q]; navmesh baking owner [Q]; Godot `NavigationServer` versus library-authoritative navigation [Q]; informal-seam data convention once the 1.1 schema is in hand [P].
