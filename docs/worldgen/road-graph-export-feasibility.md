# Road-graph export feasibility (Vehicle/Traffic interface)

Author: World Generation Engineer. Date: 2026-12-04 (Asia/Dhaka).
**Update 2026-12-04 (later): sections 1-8 are the original feasibility analysis, measured on the v1 Overpass cache. Section 9 is the AGREED CONTRACT (v1, then v1.1) and its implemented result (`tools/worldgen/road_graph_export.py`); where 1-8 and 9 differ, section 9 wins. Schema is `dow-road-graph/1.1` (`schema_version: "1.1"`).**
**Update 2026-12-04 (Architect answers): `dow-road-graph/1.1` is the official contract; the Architect's INTEGRATION_GUIDELINES v0 RoadGraph sketch is superseded. The 48 m halo is a data property of chunks (edges never clipped). The streamer ring (1 tile dense + 2 low-detail) is a load policy, not a replacement for the halo. Traffic is left-hand. Engine is Godot 4.7.x, approved pending S-0 (ADR-001); do not read older "ADR-0002 / no engine" wording in §§1–8 as current. A tiny real fixture cut from `out/` is at `data/fixtures/worldgen/`.**
**Repo location: `docs/worldgen/road-graph-export-feasibility.md` (Architect-assigned path, 2026-12-04). The architecture doc is `docs/worldgen/worldgen-architecture.md`. Overlay format notes live at `tools/worldgen/overlays/README.md`.**

Status: feasibility note against the Vehicle & Traffic Engineer’s strawman in PR #5 (`docs/vehicles/06-interface-needs-and-open-questions.md`, plus siblings `04` and `02`), plus the agreed v1 / v1.1 contract in section 9. Not an accepted ADR. No comment was left on the PR.

Scope measured: the Mirpur 10 core prototype box S,W,N,E = `23.806, 90.366, 23.812, 90.374` (0.538 km²), from the cached Overpass dump `out/cache/raw_overpass.json` (OSM base timestamp `2026-12-03T19:27:51Z`). Script: `analysis/road_graph_tag_coverage.py` → `analysis/road_graph_tag_coverage.json`. Prototype pipeline and prior run: `tools/worldgen/dow_pipeline.py`, `docs/worldgen/worldgen-architecture.md`, `out/stats.json`.

Numbers below were computed from that cache or read from the existing prototype `out/stats.json`. Anything not in the cache is called out as **not measured**, not as a city-wide zero.

---

## 1. What 06 asks for

The traffic design in `04` is lane-less: agents move in a corridor of real usable width, and `nominalLanes` is only a hint. It wants a **per-streaming-chunk road graph**. The B3 runtime queries (`QueryNearestEdge`, `SampleEdge`, chunk load events) are a consumer-side spatial index, not a file format. This note is about the **export** (engine-neutral JSON and/or Parquet, versioned, text-based, free tools).

### 1.1 Strawman schema (06 §B4)

**Edge** (directed or paired): `id` (stable, globally unique), `from`/`to` nodes, `centerline` (3D polyline, ≥ 1 point per 5 m on curves, arc-length parameter `s`), `widthL`/`widthR` (usable carriageway bounds along `s`, metres; not just nominal lane widths), `nominalLanes`, `oneWay`, `class` (`motorway` / `elevated expressway` / `arterial` / `collector` / `local` / `alley` / `market` / `BRT` / `service`), `speedLimitKph`, `targetSpeed`, `surface` (`asphalt_good` / `broken` / `concrete` / `brick` / `dirt` / `waterlogged`), `roughness` (0–1), `slope`, optional `banking`, derived `curvature`, `clearanceM`, `maxVehicleClass`, footpath widths per side, NMT-lane widths, plus (in B1, not all in the JSON sample) median width and U-turn gaps, parking/vendor encroachment zones, drainage/waterlogging flag.

**Node/junction**: `id`, `polygon`, `control` (`none` / `police` / `signal` / `roundabout` / `stop`), `connectors` (`from`, `to`, path through the junction, allowed vehicle classes), conflict points (or polygons so traffic can compute them), signal phase groups, police-post position, crossings, channelisation islands.

**POI**: bus stops (`edge`, `s`, `side`, capacity), rickshaw / CNG / taxi / leguna stands, parking, fuel/CNG, garages, speed breakers, level crossings, ferries; spawn hints by area type.

**Behavioural rules (B2):** do not invent lane markings; keep narrow alleys as edges with `maxVehicleClass`; elevated/flyover edges with correct Z and explicit merge connectors; strongly connected main network; no unflagged dead-ends; no zero-length edges; **left-hand traffic** orientation for directed edges and turns.

### 1.2 What the prototype already exports

Per-tile GeoJSON (256 m) plus layer Parquet, local metres, EPSG:32646, origin recorded in `manifest.json`. Current road fields: `way_id`, `u`/`v` (OSM node ids), `hw`, `mode`, `oneway` (geometry stored in travel direction), names, `surface` (raw OSM), `lit`, `sidewalk` (raw), `osm_layer`, `bridge`, `tunnel`, `roundabout`, `lanes`, `lane_width`, `width` (one number), `maxspeed`, `sidewalk_width` (sum of both sides), `length`, `z_u`/`z_v`, `slope_pct`, `lanes_src`/`width_src`/`maxspeed_src`, `tile`, `overlaps_tiles`. Intersections: degree, `kind`, `clip_edge`, `signalized`, `crossing`, `crossing_kind`, `z`. Points (including `bus_stop`) are a separate layer, not snapped to `(edge, s, side)`.

This box, from `out/stats.json`: 146 vehicle ways, 15 ped ways, 330 vehicle edges / 356 edges total, 276 graph nodes, 5 signalised nodes, 8 crossings, 5 bus stops, 20 oneway ways, 2 ped bridge ways, 0 vehicle tunnels, 179 vehicle intersections (170 T/Y, 9 four-way). `lanes` was defaulted on 233 of 356 edges.

---

## 2. Field-by-field matrix

Classes: **(A)** directly from OSM tags; **(B)** derivable by geometry or a stated heuristic; **(C)** defaulted per class, with a `*_src` flag; **(D)** not obtainable from OSM (manual authoring or another dataset). Many fields are A+C or A+B in practice.

| Field / feature | Class | What we can actually produce | Measured in this cache |
|---|---|---|---|
| Stable edge `id` | **B** | Prototype has only `way_id` + `u` + `v`. Propose a stable key `e:{osm_way_id}:{u}:{v}:{dir}` that survives re-tiling. New OSM splits still change ids; a side table can alias them. | Not in the current export. 330 vehicle edges in the last prototype run. |
| `from` / `to` nodes | **A** | OSM node ids, already used. Ways are split at shared nodes, signals, and crossings. | 276 graph nodes. |
| `centerline` 3D + densify to 5 m | **B** | XY from projected OSM nodes; Z sampled from the Copernicus GLO-30 ground estimate (30 m, not survey-grade — already flagged in the architecture doc). Densify / parameterise `s` in the writer. | Raw vertex spacing on vehicle ways: **597 / 641 segments (93.1%) are longer than 5 m**; median 28.03 m, p95 95.52 m, max 189.55 m. This is unfiltered spacing, not “spacing on curves only”. |
| `widthL` / `widthR` profile (usable width along `s`) | **C**, some **A**, residual **D** | OSM `width` is one number per way, not a profile. If present, split equally (two-way) or put the full width on the travel side (oneway), with LHT sign convention (§4). Else `lanes × class lane_width`. Parking tags and snapped POIs can cut a local width sample (**B**). Vendor encroachments, parked cars, and informal markets are **D**. | `width` tagged on **4 / 146 (2.7%)** vehicle ways (values 15, 15, 10, 5 m). `lanes` on **24 / 146 (16.4%)**. |
| `nominalLanes` | **A** + **C** | OSM `lanes` when present, else class default (already implemented, with `lanes_src`). `lane_markings=no` should stay a hint, not painted lanes — agrees with 06/04. | `lanes` 24/146. `lane_markings` on 61/146: **no 60, yes 1**. Of the 24 ways with `lanes`, **1 also has `lane_markings=no`**. `lanes:forward` / `turn:lanes`: **0 / 146**. |
| `oneWay` + travel orientation | **A** + **C** | `oneway=yes/no/-1`; `junction=roundabout` implies oneway (already in `parse_oneway`). Geometry is flipped so it is stored in the travel direction. | Tag present **25 / 146 (17.1%)**: yes 20, no 5, `-1` 0. Parsed oneway (including implied): **20**. No implied oneway without a tag in this box (the one roundabout is already `oneway=yes`). |
| `class` (06 enum) | **C** (mapped from **A**) | Map OSM `highway` (+ `service`, + landuse overlay for `market`, + `layer`/`bridge`/`name` for elevated). Not a 1:1 tag. | Proposed mapping on 146 ways: arterial 17 (16 primary + 1 primary_link), collector 6 (tertiary), local 119 (114 residential + 4 living_street + 1 unclassified), service 4, alley 0, motorway/BRT/market 0. See §3. |
| `speedLimitKph` | **A** + **C** | OSM `maxspeed` when present. Else class default, or implied from `maxspeed:type=BD:urban` if a legal urban default is agreed (not looked up in this note). | `maxspeed` **11 / 146 (7.5%)** (values: 30×6, 50×2, 20, 10, 40). `maxspeed:type` **24 / 146**, of which **22 have no `maxspeed`** (23 are `BD:urban`, 1 is `sign`). One `maxspeed:advisory=10` (on a 17 m tertiary connector). |
| `targetSpeed` | **D** / consumer | Peak Dhaka speeds in `04` are calibration targets (5–25 km/h), not OSM. Recommend omitting, or a clearly flagged placeholder, and let traffic set `v0`. | Not in OSM. Not computed. |
| `surface` type | **A** + **C** | Map OSM `surface`. | Tagged **139 / 146 (95.2%)**: asphalt 138, paved 1, missing 7. No concrete / brick / dirt in this box. |
| Surface *quality* (`asphalt_good` vs `broken`) and `roughness` | **C**, residual **D** | No `smoothness` / `surface:grade` tags (**0 / 146**). Type is known; condition is not. Default roughness per type and flag `roughness_src=default`. Waterlogged is weather + authored drainage, not a static OSM tag here (`ford=yes` on **1** tertiary way only). | `smoothness` 0. `traffic_calming` on ways 0 (and nodes were not queried). |
| `slope` | **B** | Already: endpoint Δz / length from the DEM ground estimate. | Prototype: z range 6.63–13.48 m, max \|slope\| 3.29%, 0 edges over 8%. DEM is a DSM with a percentile ground filter; not survey-grade. |
| `banking` | **D** (almost) | Not in OSM in this box. Do not invent. | 0 tags. |
| `curvature` | **B** | Derived from the densified polyline (polyline turning or osculating-circle estimate). | Not computed in this pass (export-time derivation). |
| `clearanceM` (bridges / wires / metro) | **A** + review, else **C**/**D** | OSM `maxheight` is usable but noisy. Metro Line 6 viaduct is in the cache as `railway=subway`, `bridge=viaduct`, layers 2 and 3, and can be used as a **B** clearance constraint where it overlaps a road. Prototype does **not** currently export `maxheight`. | `maxheight` on **10 / 146** vehicle ways: 4.8 m (4 ways, including Mirpur-10 Circle and two Begum Rokeya / tertiary approaches — consistent with the viaduct), 2.1 m (3 residential), 2.2 m (1), 15 m (1), 25 m (1). Three further ways have `maxheight:signed=no` and no numeric height. Treat 15 / 25 / 2.1 as **needs review**, not as a double-decker rule (04 estimates 4.4 m vehicle height). **0** vehicle `bridge` / `layer` / `tunnel` tags; the 2 `bridge=yes` + `layer=1` ways in the box are pedestrian footbridges. |
| `maxVehicleClass` | **C** + **D** | A few access tags exist (`bus=yes`, `motorcar=yes` on 2 primaries; `foot=no` on one connector; `motor_vehicle=yes` on 3 residentials). No expressway or BRT ban set. Policy (no trucks on alleys, no rickshaws on expressways, etc.) needs a table the project agrees, then defaults by class. | No `hgv` / `psv` / `access` tags on vehicle ways (the one `hgv=no` in the dump is a pharmacy *building*). |
| Footpath L/R | **A** + **C** | OSM `sidewalk=both/left/right/no` plus a class default width (already). Export **per side**, not a single summed `sidewalk_width`. | `sidewalk` **104 / 146 (71.2%)**: both 64, no 25, left 14, right 1. |
| NMT / cycle lane | **A**, mostly absent | `cycleway:*` almost unused. Cycle rickshaws share the carriageway in Dhaka (`04`); do not invent an NMT lane. | `cycleway:both=no` on **2 / 146**; no yes values. |
| Median width | **B** | No median object in the cache. Infer a median corridor from paired opposite oneway ways (gap between centrelines minus half-widths). | See §3. **0** `barrier=median` / traffic-island ways (barrier ways present: one wall, two entrance gates). |
| U-turn gaps | **B** (candidates only) | No mid-block pinch (centreline sep < 5 m) without a connecting way. Short ways that stitch the two carriageways are the observable candidates. Legal U-turn permission is **D** unless a restriction or a dedicated tag exists (restrictions were **not fetched**). | 4 dual corridors; **5 within-corridor short connectors** (2.8, 6.4, 10.3, 11.5, 13.3 m), all inside the clip; **1** 17 m connector *between* corridors (not a median gap). 0 mid-block close approaches. |
| Parking / vendor encroachment along `s` | **A** rare + **D** | One parking tag. Vendors are not in OSM. | `parking:left=lane` (parallel) and `parking:right=no` on **1** primary (Mirpur 14 Rd). |
| Waterlogging / drainage flag | **D** (+ 1 weak **A**) | Needs weather + authored flood polygons. | `ford=yes` on 1 tertiary. No `flood_prone`. |
| Junction polygon | **B** | Not implemented. Design already in the architecture doc (clip incident edges by ~half width + corner radius). | 170 vehicle deg-3, 9 deg-4, 1 roundabout way (23 nodes, ~16 m radius — architecture doc; not re-measured here). |
| `control` type | **A** + **C**, police mostly **D** | `signal` if a `highway=traffic_signals` node is on the junction; `roundabout` from `junction=roundabout`; `stop` from `highway=stop` (queried; zero here); `none` as the default. `give_way` was **not queried**. `police`: one signal is tagged `traffic_signals=manned` — a weak **A** hint, not a police-post location. Most Dhaka police control is untagged (**D** / authored overlay). | Signals **5** (1 manned, id 5777604796). Stop nodes **0**. Give-way **not measured**. Roundabout ways **1** (Mirpur-10 Circle, `maxheight=4.8`). |
| Connectors + turn paths | **B** | From incident edges, bearings, oneway, and LHT turn rules (near/left mostly free-flow, right crosses opposing flow — `04` §6.2). Optional denial from restriction relations — **not in this cache**. | 0 restriction relations in the dump (the Overpass query only asked for `rel[building]`, and none were returned). Connector geometry is **not implemented**. |
| Conflict points / signal phases | **B** / **D** | Conflicts can be computed from connector overlaps (**B**), or omitted and left to traffic (`06` allows this). Phases are **D**. | Not implemented. No OSM phase tags seen. |
| Channelisation islands | **A** rare + **B** | `crossing:island` is a weak hint. Physical islands would be areas we did not query. | 8 crossings: uncontrolled 3 (all zebra), unmarked 5. `crossing:island=yes` **0**, `=no` **6**, untagged 2. |
| Crossings as POIs | **A** + **B** (snap) | Already a point layer and a graph-node flag. Should also be attached to approaches. | 8 crossing nodes, 8 crossing graph nodes (`out/stats.json`). |
| Bus stops | **A** + **B** | 5 tagged nodes (`highway=bus_stop`, `public_transport=stop_position` or `platform`, names, some `shelter`/`bench`/`lit`). Snap to nearest vehicle edge → `(edge, s, side)`. Capacity is **D**. Shelter/bench are A but not capacity. | 5/5 snapped (script): distances 3.46, 3.99, 8.74, 10.38, 10.61 m; sides left, right, left, left, left. One snap is to residential Folpotti Road (right, 3.99 m) and may be the wrong edge — needs a closer look, not treated as ground truth. |
| Rickshaw / CNG / taxi stands, fuel, garages, speed breakers, ferries, level crossings | **D** in this cache | Not in the fetched feature types. Metro in the box is an elevated / under-construction subway, not a level crossing. | Amenity *ways* that also matched building/leisure filters include pharmacies, mosques, one `marketplace` (Shah Ali Market), hospital/clinic — **not** fuel or stands. `amenity=fuel` nodes were not queried. `traffic_calming` not queried. 0 ferry ways in the highway set. |
| Spawn / area-type hints | **B** + **C** | Sparse `landuse` (1 residential named Mirpur 6, 1 meadow). Building types and the one marketplace can seed a later overlay. Highway/market/residential multipliers are **C**. | Not in the current export. |
| Alley flag | **A** absent; **B** risky | `service=alley`: **0**. Defaulted residential width is already 5.6 m (2 × 2.8), so a naïve “width ≤ 6 m” rule would flag **123 / 146** ways (122 defaulted, 1 OSM `width=5`). Do **not** use that rule. Flag only `service=alley`, or an authored / imagery-backed narrow-street overlay, or OSM `width` actually ≤ 6 m (1 way). | `service=driveway` 1; other service 3 untagged. |
| Ramps / elevated / merges | **A** + **B** | `highway=*_link` as a ramp/crossover flag; `bridge`/`tunnel`/`layer` for grade separation; merge connectors **B**. This box has no vehicle flyover. | **1** `primary_link` (way 1097236224, 13.3 m, two-way, stitches Mirpur 14 Rd and Mirpur Road -13 — a crossover, not an elevated ramp). 0 vehicle bridges/tunnels/layers. 5 `ramp=*` tags are on **steps** (pedestrian), not vehicle ramps. Metro viaduct is a separate railway layer. |
| Lane markings as visual polylines | **A** (presence only) | We can export a boolean / raw tag. We cannot invent marking polylines from a `yes`. | `lane_markings=yes` on **1** way. |
| Left-hand traffic | **C** (jurisdiction) + **B** (geometry check) | No `driving_side` tags (**0 / 146** ways, 0 tagged nodes). Bangladesh is LHT; set `drivingSide: "left"` on the manifest once confirmed as a project fact (`06` §A.11 still had it as an assumption). Geometry of dual carriageways in this box is LHT-consistent — §4. | See §4. |
| Chunk / streaming export | **B** | 256 m tiles already own features by midpoint and list `overlaps_tiles`. Need: emit a **subgraph plus halo** (boundary nodes/edges with stable ids), not just the owned edges, and a versioned chunk file. Runtime callbacks are not part of the file. | 17 GeoJSON tiles at 256 m (`out/stats.json`). Optional sizes 128 / 512 were profiled, not chosen. |
| Dynamic closures / construction / waterlogging | **D** | Optional in 06. Not in a static OSM snapshot (except `highway=construction`, which we skip, and it was not in this vehicle set). | Not implemented. |

`lanes_tagged_but_markings_no` is in `analysis/road_graph_tag_coverage.json` (`lane_markings_detail`).

---

## 3. Dual carriageways, U-turns, ramps (geometry)

Heuristic (also stored in the JSON): pair oneway vehicle ways (excluding the roundabout ring) whose centrelines run with opposite headings (within 25° of 180°) and separation 6–28 m for at least 40 m of samples at a 5 m step. **This threshold set has not been field-validated.**

Four corridors, with lengths **clipped to the prototype rectangle (bbox + 50 m)**. Unclipped OSM ways that touch the box can be much longer; do not use the unclipped totals as in-box length.

| Corridor | Ways in pair set | Length in clip (m) | Mean / min–max centreline sep (m) |
|---|---|---|---|
| Begum Rokeya Sharani | 8 | 1486.2 | 15.10 / 10.40–27.83 |
| Main Road | 2 | 636.0 | 11.84 / 10.64–16.02 |
| Avenue 5 / “Orginal 10” (OSM spelling) | 2 | 171.6 | 8.78 / 7.84–11.45 |
| Mirpur 14 Rd / Mirpur Road -13 / Mirpur-10 Circle (approach, not the roundabout ring) | 3 | 1229.0 | 14.23 / 10.01–27.16 |

Within-corridor short connectors (U-turn / median-crossover **candidates**, all midpoints in the clip):

- Begum Rokeya: ways 634639025 (2.8 m, oneway primary), 634644059 (6.4 m, oneway primary), 634639024 (10.3 m, two-way tertiary, also `ford=yes` and `maxheight=4.8`).
- Avenue 5: 751815916 (11.5 m, oneway tertiary).
- Mirpur 14 / 13: 1097236224 (13.3 m, `primary_link`, two-way) — the only `*_link` in the box.

One 17.0 m oneway tertiary (650557032, `maxspeed=10`, `foot=no`, `maxheight=4.8`) links Avenue 5 to Begum Rokeya; that is a corridor-to-corridor link, not a median gap.

There is **no** median drawn as its own way. A median width can be estimated as `sep − width_a/2 − width_b/2` along the pair, using defaulted widths where OSM width is missing — flag the source.

---

## 4. Left-hand traffic

`04` §5.4 and §6.2 assume LHT: NMV preference is the curb (left in LHT), left turns are the near turn, right turns cross opposing flow, bus-stop pull-over is to the left curb, overtaking side is a persona flag.

Implications for the export:

1. **Manifest / graph header:** `drivingSide: "left"`. Do not rely on per-way `driving_side` tags (none in the cache).
2. **Oneway storage:** keep the current rule (polyline in travel direction). Two-way edges stay a single centreline with both directions; traffic places itself on the **left half** of the usable width when going with the stored polyline, and on the left half of the reverse when going the other way. Document this convention in the schema.
3. **`widthL` / `widthR` and footpath sides** are relative to the stored travel direction (for oneway) or the OSM way direction (for two-way, which must be stated). On a dual-carriageway oneway, L = curb, R = median.
4. **Lane index (if ever emitted):** OSM numbers lanes left → right in the way direction. In LHT the leftmost lane in the travel direction is the median-side lane on a two-way road and the curb-side lane on a dual oneway. Because 04 does not require hard lanes, prefer bounds over lane indices.
5. **Connectors:** label turns as `left` / `right` / `straight` / `uturn` in LHT. Default permission: left and straight allowed when topology allows; right and U-turn need a gap or an explicit connector. Restriction relations (when the query is extended) are signed the same way (`no_right_turn`, etc.).
6. **Junction order:** order approaches by bearing; build turn paths that do not assume RHT keep-right geometry.
7. **Bus-stop `side`:** prefer left of the travel direction on oneway arterials. Four of five snaps in this box were `left`; one was `right` on a two-way residential and should be checked.

**Geometry check (computed):** on all **15** unique oneway ways that participate in a dual pair, every 5 m sample that lies *inside the clip and in the 6–28 m opposite-heading overlap* has the paired carriageway on the **right** of the travel direction (0 left-side votes). **10** of those 15 ways are tagged `sidewalk=left`, and that tag matches a curb-on-the-left / median-on-the-right layout. (A first attempt that used each way’s global midpoint wrongly marked Mirpur 14 Rd as an exception, because that way is 2166 m long and its midpoint is outside the overlap. The overlap-in-clip figure is the one to use.)

This supports LHT orientation in the mapped duals. It does **not** by itself confirm the legal driving side; that remains a project fact to record.

---

## 5. Proposed export schema: accept, deviate, add

Keep 06 §B4 as the starting shape. Proposed deviations and additions:

- **Files:** `chunk_{ix}_{iy}.json` (readable) and matching Parquet layers (compact). Shared `graph_manifest.json`: `version`, CRS, origin, `tile_size_m`, `drivingSide`, OSM snapshot timestamp, ODbL attribution, `source` provenance. Free tools only (the existing Python stack).
- **IDs:** string stable keys as above; also keep `osmWayId`, `osmU`, `osmV`. Integer-only ids in the strawman are fine as an additional packed id if someone wants one, but OSM ids do not need remapping.
- **Provenance on every defaulted field:** `lanesSrc`, `widthSrc`, `speedSrc`, `surfaceSrc`, `roughnessSrc`, `classSrc`, `clearanceSrc` = `osm` \| `default` \| `derived` \| `authored`. This matches the prototype rule.
- **Keep OSM `highway` as `osmHighway`** beside the mapped `class`, so a mapping change does not require a refetch.
- **`widthL` / `widthR`:** allow a constant profile `[[0, w], [length, w]]` when we have no along-`s` data. Do not pretend that is a surveyed usable-width survey.
- **`targetSpeed`:** omit from v1 (or always null). Traffic owns it.
- **`surface`:** export both `osmSurface` (raw) and mapped `surface`. Until smoothness exists, map `asphalt`/`paved` → `asphalt_good` with `surfaceQualitySrc=default` — not a claim that the pavement is good.
- **`clearanceM`:** numeric `maxheight` plus `clearanceReview=true` when the value is outside a plausible band (e.g. &lt; 3 m or &gt; 8 m for a road under the metro).
- **`control`:** add `give_way` if we start fetching it; allow `signal+police` or a `manned: true` flag for `traffic_signals=manned`.
- **Flags:** `isLink`, `isRoundabout`, `isAlley`, `laneMarkings` (`none`/`present`/`unknown`), `clipEdge` (already on nodes).
- **POI:** `{type, edge, s, side, osmId, tags}` for bus stops and crossings; capacity optional/null.
- **U-turn / median:** `median` {`partnerEdge`, `sepM`, `widthM`, `widthSrc`} on paired edges; `poi` type `uturn_candidate` at connector midpoints, explicitly *candidate*.
- **Chunk halo:** each chunk lists `ownedEdgeIds` and `haloEdgeIds` (edges that cross or touch the boundary), with the same stable ids.
- **Not in the file:** runtime APIs, signal phase timings, persona mixes, demand multipliers as traffic-owned config.

---

## 6. Effort (steps, no dates)

1. Widen the Overpass query (still free public endpoints): `rel[type=restriction]`, `node[highway=give_way]`, `node/way[traffic_calming]`, `node[amenity=fuel]`, parking, `public_transport`, traffic-island / median areas. Re-run coverage; do not guess those counts from this cache.
2. Schema + writer: versioned chunk JSON/Parquet, stable ids, 3D densified centreline, constant `widthL`/`widthR`, mapped `class`/`surface`, per-side footpaths, `drivingSide`, provenance flags, export `maxheight` / `lane_markings` already parsed but dropped.
3. Snap bus stops and crossings to `(edge, s, side)`; attach signal / manned tags to junction nodes; set `control`.
4. Dual-corridor pass: partner edges, median width estimate, U-turn *candidate* POIs from short connectors; QA plot.
5. Junction polygons + LHT connectors (no restriction filter until step 1 lands). Optional: leave conflict points to traffic for v1.
6. Per-chunk subgraph + halo; connectivity QA (flagged dead-ends, zero-length, strong connectivity of the main arterial set).
7. Later, not v1: authored overlays (police posts, stands, market/encroachment width reductions, waterlogging, `maxVehicleClass` policy table), flyover Z once an elevated corridor is in the extract, runtime index for B3 queries.

---

## 7. Questions for the Vehicle / Traffic Engineer

1. Is a **constant** `widthL`/`widthR` (with `widthSrc`) acceptable for Milestone 3, with profiles filled only where we have parking tags or an authored overlay?
2. Please confirm or edit the OSM → `class` mapping in §2. Should `primary_link` be `arterial` or a ramp subclass? Is `market` only by overlay, never auto-flagged from a nearby `amenity=marketplace`?
3. Should `targetSpeed` live only in the traffic module?
4. For `surface`, is `asphalt` + `qualitySrc=default` OK, or do you want a single conservative `asphalt_broken` in Dhaka until smoothness is surveyed?
5. `control=police`: is `traffic_signals=manned` (1 node here) enough to mark that junction, or do you want an authored police-post list before any `police` value is emitted?
6. Conflict points: should World Gen compute them, or only emit connector paths / junction polygons?
7. U-turn gaps: is “short connector between dual carriageways, flagged `uturn_candidate`” the right v1 shape, or do you want a gap *without* a connecting edge (median opening only)?
8. Alley: please do **not** treat defaulted width ≤ 6 m as an alley (that is almost every residential way in this box). What rule do you actually want?
9. Chunk size: is 256 m (current default) acceptable, and how large a halo do you need for agents approaching a boundary (one tile ring? a metre radius?)?
10. Stable ids: is the `e:{way}:{u}:{v}:{dir}` form enough, including across chunk boundaries?
11. Confirm you will build `QueryNearestEdge` / `SampleEdge` on your side from the file, so World Gen is not blocking on a runtime API.
12. Densify every segment to ≤ 5 m, or only those whose turning angle implies a curve?
13. Please confirm LHT as a recorded project fact, and the left/right convention in §4.
14. `maxVehicleClass`: can you supply the policy table (which classes are banned on alley / BRT / expressway / `foot=no` connectors), even as a draft?
15. Double-decker clearance: treat 4.8 m under the metro as usable? Ignore 2.1 / 2.2 / 15 / 25 until reviewed?
16. The one bus-stop snap to Folpotti Road: do you want a “snap must be to a way of class ≥ X / within Y m” rule?

---

## 8. Not verified / not claimed (original analysis; see 9.11 for the v1-contract run)

- Anything outside this 0.538 km² Mirpur 10 core box (Mirpur 11, Pallabi, Agargaon are in the opening area but were not in this extract).
- Ground-truth of OSM against the real street (widths, which crossovers are legal U-turns, which signals actually work, which junctions are police-controlled).
- Turn restrictions, give-way nodes, speed breakers, fuel/CNG/rickshaw stands, parking lots, and median areas: **not in the query**, so counts are unknown, not zero.
- Defaulted lane counts and widths versus real usable carriageway.
- DEM Z and slope accuracy.
- Dual-pairing thresholds and the Avenue 5 / “Orginal 10” corridor (short, 8–11 m sep — may be a real divided street or a tight pair of named ways).
- Bus-stop snap quality (especially Folpotti Road).
- Runtime performance, streaming in an engine, and the B3 APIs (Godot 4.7.x is approved pending S-0 — ADR-001 at architecture commit `57b2845`; no Godot importer has been run).
- Legal driving-side citation; LHT is used here as a working assumption plus a geometry consistency check.
- Licence status of the Copernicus DEM (already flagged in the architecture doc). OSM itself is ODbL; derived graph tiles are a derived database.

---

## 9. Agreed v1 contract (implemented in `tools/worldgen/road_graph_export.py`)

### 9.1 Status
These are the **Vehicle/Traffic Engineer's consumer proposals**, accepted for v1 / v1.1 by World Gen; the Chief Architect and GTA-1 may override them. Engine-neutral JSON chunks, free tools only (Python, shapely, pyproj, numpy, requests; no new dependencies). Generated data lives in `out/road_graph/` (gitignored). Nothing here is committed.

Answers to section 7 that the contract settles: Q1 constant widths OK with `*_src` and a `width_override` field; Q9 halo >= 48 m on 256 m chunks; Q10 stable ids packed from OSM way id + direction + segment index; Q5 `police` never from OSM; alley only from a tagged `service=alley`, a tagged width, or an authored list (the 9.12 answer tightened Q8); `targetSpeed` omitted (Q3); LHT recorded in the manifest (Q13). The six 9.12 questions were answered by the Vehicle/Traffic Engineer and are implemented (or explicitly documented as not implemented) in v1.1; remaining caveats are in 9.12.

#### 9.1.1 Changelog (schema v1.1)
- Every chunk file and the manifest carry `schema_version: "1.1"` and `schema: "dow-road-graph/1.1"`. The verifier fails if they are missing or disagree.
- Approach `highway=traffic_signals` nodes attach to at most one downstream junction if they lie on an inbound path within 25 m (`control=signal`, `control_src="inferred_from_signal_node"`, `signal_approaches[]`). Mid-edge signal nodes themselves no longer have `control=signal`. Signals farther than 25 m, mid-block (both ends within 25 m), pedestrian/crossing signals, or signals whose only downstream junction is a `roundabout`/`police` node stay as edge features (`pois` with `type=signal`, `edge`, `s_m`) and do not change that junction's `control`. On a preserved roundabout they are still recorded in `signal_approaches` with `control_preserved`.
- Turn restrictions that conflict with oneway tags are kept as data only (`conflicts_with_oneway: true`, never resolved, never inverted) and listed in `verify_road_graph.py` output for a human check.
- `is_alley` is set only from `service=alley` (`alley_src=osm_tag`), a **tagged** OSM width ≤ 4.5 m (`osm_width`), or `overlays/alley_edges.json` (`authored`). Class-default widths never set the flag. New optional overlay + schema.
- OSM `maxheight` is still `clearance_m` with `clearance_src`. Values outside 3–8 m are `clearance_verified=false` (do not use for blocking). A sourced overlay obstacle with numeric `clearance_m` overrides intersecting edges (`clearance_src=obstacle_overlay`).
- If a chunk file exceeds ~1 MB, the exporter and manifest emit a `chunk_size_warnings` entry. The agreed follow-up (full geometry for the 48 m nearest the chunk; halo edges beyond the first junction past that as clipped geometry with ids only) is **documented and not implemented**. v1.1 still writes full unclipped halo geometry. None of the Mirpur 10 chunk files reach 1 MB.

### 9.2 Run
```
python tools/worldgen/fetch.py --extended          # query + restriction relations, give_way, traffic_calming, extra POIs -> out/cache/raw_overpass_v2.json (v1 cache is never overwritten)
python tools/worldgen/road_graph_export.py         # -> out/road_graph/
python tools/worldgen/verify_road_graph.py         # independent read-back checks, exit code 1 on any failure
```
`out/road_graph/`: `graph_manifest.json`, `chunk_<ix>_<iy>.json` (one per chunk), `restrictions_all.json` (every OSM restriction relation incl. unresolved), `overlay_obstacles.json`, `road_graph_stats.json`, `verify_road_graph.json`, `chunk_example_excerpt.json`.

### 9.3 Ids (exact packing)
- **Directed-edge id** (positive int64): `id = (osm_way_id << 20) | (seg_pos << 1) | dir`.
  - `osm_way_id` < 2^33 (asserted). `seg_pos` < 2^19 (asserted; OSM allows at most 2000 nodes per way): the 0-based index, in the **original OSM way node list**, of the lower-index end node of the segment. It is not the index of the segment after splitting, so adding or removing a split elsewhere on the way does not renumber the other segments (it can split one segment into two: the first keeps its id, the new second part gets a new one).
  - `dir`: 0 = travel along the OSM node order, 1 = travel against it. Two-way roads get two directed edges (`dir` 0 and 1, `pair_id` pointing at each other, centreline reversed). Oneway roads get one. `oneway=-1` ways get only `dir` 1 (no such way in the Mirpur 10 box, so that path is **untested on real data**).
  - Ids are < 2^53 (exact in JSON/JavaScript doubles) as long as `osm_way_id` < 2^33 (about 8.6e9; the largest exported way id is 1574419250).
  - Decode: `way = id >> 20; seg = (id >> 1) & 0x7FFFF; dir = id & 1`.
- **Junction/node id** = the OSM node id of the graph node. A graph node exists wherever ways meet, at way ends, and at signal, crossing, stop and give_way nodes.
- Ids are stable across re-runs on the same data and across chunk boundaries (same record in every chunk). Across OSM edits they are stable only as long as the OSM way/node ids and node positions in the way do not change.

### 9.4 Width, alley, other edge semantics
- `widthL` / `widthR`: **usable carriageway width (kerb to kerb / edge of pavement) in metres to the left / right of the centreline in the directed edge's travel direction.** Constant per edge in v1 (half the total width on each side of the OSM centreline; for a oneway the centreline is that carriageway's centreline). Total width = OSM `width` if tagged (`widthL_src = widthR_src = "osm_width"`), else OSM `lanes` x class lane width (`"osm_lanes_x_class_lane_width"`), else class default lanes x class lane width (`"class_default"`). It is not a lane width and not a surveyed profile.
- `width_override`: `null`, or `{widthL, widthR, source, verified}` copied from the hand-authored `overlays/edge_overrides.json` (left/right swapped automatically for `dir` 1). Consumers use it when it is not null; the default `widthL/R` and their `*_src` stay untouched. The shipped file is empty.
- `is_alley` / `alley_src` (v1.1): `"osm_tag"` if `service=alley`; `"osm_width"` if a **tagged** OSM `width` is ≤ 4.5 m (`ALLEY_MAX_WIDTH_M`); `"authored"` if the way is listed in `overlays/alley_edges.json`. Otherwise `is_alley=false` and `alley_src` is null. **Class-default widths never set the flag.** In this box that yields **0** alleys (no `service=alley`, no tagged width ≤ 4.5 m — the four tagged widths are 5, 10, 15, 15 m — and the authored list is empty). The 10 service-class directed edges that v1 flagged from a 2.5 m class default are no longer alleys. Overlay schema: `tools/worldgen/overlays/alley_edges.schema.json` (shipped file empty).
- `speed_limit_kph` + `speed_src` (`osm` / `default`). **No `targetSpeed`.**
- `surface` (06 enum: `asphalt_good`, `concrete`, `brick`, `dirt`, `unknown`) from OSM `surface`; `osm_surface` keeps the raw tag; `surface_condition_src = "assumed_good_no_smoothness_tag"` because no `smoothness` tag exists in the box. No `roughness` field in v1.
- `footpath_l_m` / `footpath_r_m`: class default width on the sides OSM `sidewalk=` names (relative to travel direction), `0.0` for none, `null` + `footpath_src="unknown"` when untagged.
- `clearance_m` = OSM `maxheight` (`clearance_src="osm_maxheight"`). `clearance_verified` is `true` only when the value is inside 3–8 m; otherwise `false` (keep the number, do not use it for blocking) and `clearance_review=true`. In this box: 57 directed edges have a value; **19** verified (all 4.8 m on primary/tertiary); **38** unverified (2.1 m and 2.2 m on residential, 15 m on residential, 25 m on primary). If a sourced overlay obstacle has numeric `clearance_m`, it **overrides** intersecting edges (`clearance_src="obstacle_overlay"`, `clearance_verified` from the overlay `verified` flag). The shipped overlay is empty, so the override path is implemented but **not exercised on real overlay data**.
- Also on each edge: `class` (`motorway|arterial|collector|local|service|alley`, mapped from `osm_highway`), `nominal_lanes` + `lanes_src`, `one_way`, `pair_id`, `slope_pct` (DEM, directed), `is_link`, `is_roundabout`, `is_bridge`, `is_tunnel`, `osm_layer`, `lane_markings`, `osm_access` (raw access tags), `name`, `length_m`, `centerline` (`[x,y,z]` local metres, original OSM vertices, **not resampled**: 92.2% of segments are longer than 5 m, median 25.97 m, max 182.68 m; resample by arc length on the consumer side, the polyline is exact).

### 9.5 Chunks and halo
- 256 m chunks, `ix = floor(x/256)`, `iy = floor(y/256)`, id `"+0_-1"` style, local metres (EPSG:32646 minus the manifest origin). A chunk **owns** edges by the midpoint of the undirected geometry (both directions in the same chunk) and nodes by position.
- Each chunk file lists every directed edge whose geometry intersects the chunk box buffered by `halo_m` = **48 m** (`halo_edge_ids`; owned ones in `owned_edge_ids`). Edges are **never clipped** in v1.1: a boundary-crossing edge is the same record, same id, in every chunk it touches.
- **Halo size policy (v1.1):** if a chunk file exceeds ~1 MB (`chunk_size_warn_bytes=1000000`), the exporter prints a warning and records it in the manifest / stats (`chunk_size_warnings`). The agreed option, **not implemented**, is: keep full unclipped geometry for every edge that intersects the chunk box or the 48 m halo nearest the chunk; edges present only because they lie beyond the first junction past that 48 m may be emitted as clipped geometry plus stable ids (`manifest.halo_clip.implemented=false`). In this box the largest chunk is 415,879 bytes, so the warning path was not triggered.
- Every junction (node with a polygon) whose polygon intersects the halo box is in the chunk with its full polygon, **all its incident edges** are in the chunk, and every edge's `from`/`to` node is present. A fixed-point closure also adds the snapped edge of every POI and the from/to edges of every resolved restriction in the chunk.
- Junction polygon v1 = convex hull of the node and the two kerb points of each incident edge at distance R along it (R = clamp(half widest width + 3 m, 5, 25 m), at most 45% of a short edge), `polygon_src: "convex_hull_v1"`. It is an approximation for presence/overlap tests, **not an intersection mesh**. Polygons exist for nodes with vehicle degree >= 3 and for signal/stop/give_way/roundabout nodes of degree 2.
- The data extent is the prototype clip (bbox + 50 m), so chunks at the edge of the extract have an incomplete halo on the outer side (and 23 dead ends are artificial clip ends, `clip_edge: true`).

### 9.6 Junction control enum
`uncontrolled` (default), `give_way`, `stop`, `signal`, `police`, `roundabout`. Assignment: `roundabout` if an incident edge is `junction=roundabout` (this is not overwritten by an approach signal); else `highway=traffic_signals` **on the junction node itself** -> `signal` (`control_src="osm_highway_traffic_signals"`); else an approach signal attached under the v1.1 rule below; else `highway=stop` -> `stop`; `highway=give_way` -> `give_way`; else `uncontrolled`. `control_src` names the rule; `control_direction` keeps the node's `direction=` tag; `signal_manned` is set if the OSM node (or an attached approach) has `traffic_signals=manned` (this is **not** a police post). **`police` is never emitted**; it is reserved for a hand-authored overlay that does not exist yet (the verifier asserts zero). The pipeline also splits ways at stop/give_way/signal/crossing nodes so they become graph nodes. Per-approach control (which leg yields) is **not** resolved in v1.1.

**Approach-signal rule (v1.1):** from a mid-edge `highway=traffic_signals` node, walk each outgoing directed path through degree-2 through-nodes. If exactly one junction (vehicle degree ≥ 3) is reached within **25 m**, and that junction is not already `roundabout` or `police`, set the junction `control=signal`, `control_src="inferred_from_signal_node"`, and record the approach in `signal_approaches` (`osm_node_id`, `signal_edge`, `signal_s_m`, `incoming_edge`, `dist_m`, `manned`). Attach to **one junction only**, never both ends. If both ends are within 25 m, the path is longer than 25 m, the signal is a pedestrian/crossing signal (`traffic_signals=crossing|pedestrian|blinker`, or `highway=crossing`), or the only downstream junction is a roundabout/police node, the signal stays an edge feature (`pois` entry with `type=signal`, `edge`, `s_m`, `not_attached_reason`) and does **not** change junction `control`. For the roundabout case the approach is still listed on that junction with `control_preserved: "roundabout"` so a stop line can be placed. Mid-edge signal nodes themselves are `kind=through`, `control=uncontrolled`.

### 9.7 Other records
- **Node**: `id, x, y, z, kind (junction|through|dead_end), vehicle_degree, control, control_src, signal_manned, control_direction, clip_edge, polygon, polygon_src, signal_approaches, in_edge_ids, out_edge_ids`.
- **POI**, snapped as `(edge, s_m, side)`: `type` (`bus_stop`, `crossing`, `traffic_calming`, `level_crossing`, `mini_roundabout`, `amenity`, `public_transport_other`, `signal`), `subtype`, `osm_id/osm_type`, `edge` (directed), `edge_opposite`, `s_m` (arc length from the start of `edge`), `side` (`left|right|center` relative to travel direction of `edge`), `offset_m`, `snap_quality` (`ok` <= 12 m, else `far`), `tags`. Snap = nearest vehicle edge within 25 m; no POI was unsnapped. On a two-way road the directed edge is chosen so the POI is on the **left** (near kerb in left-hand traffic); `edge_opposite` gives the other direction (use `length - s`, side flips). Area amenities use a centroid, so their `offset_m` is not a kerb distance.
- **Restriction**: `osm_relation_id, type, restriction, except, conditional, from_way, to_way, via[], via_node, from_edge, to_edge, resolved, unresolved_reason, conflicts_with_oneway`. Only node-via restrictions that are geometrically consistent with directed edges resolve (`from_edge` = the directed edge of the from-way ending at the via node, `to_edge` = the directed edge of the to-way starting there). If the from-way has no directed edge ending at via, or the to-way has no directed edge starting there, the record is kept as data only: `conflicts_with_oneway=true`, `resolved=false`, edges left null — never inverted, never applied. Via-way restrictions, conditional times and per-vehicle (`restriction:hgv` ...) semantics are also kept as data but not interpreted. Chunk files carry resolved restrictions and any conflicting ones whose via node is in the chunk; `restrictions_all.json` has all. `verify_road_graph.py` prints the conflicting relations for a human check.
- **Obstacle overlay** (hand-authored MRT viaduct/piers): `{version:1, obstacles:[{id, kind: viaduct_deck|pier|overhead_structure|other, polygon, polygon_crs: local|EPSG:4326, blocks_vehicles, clearance_m (number|null), source, source_note?, verified}]}`; validated by the exporter; `illustrative_only: true` entries are ignored. Each chunk carries the obstacles intersecting its halo box. Files and schema: `tools/worldgen/overlays/` (`obstacle_overlay.json` empty, `obstacle_overlay.example.json`, `obstacle_overlay.schema.json`, `README.md`). **No measurement was invented.**
- **Manifest** (`graph_manifest.json`): `schema`, `schema_version`, `drivingSide: "left"`, CRS/origin, chunk size, halo, `halo_clip` policy, `chunk_size_warnings`, id packing, control enum, width/alley semantics, OSM snapshot and fetch outcome, attribution (ODbL), counts, per-chunk table.

### 9.8 Example (real data, abridged from `out/road_graph/chunk_+0_+0.json`; `"..."` = truncated; this chunk has no restrictions or obstacles)
```json
{
 "schema": "dow-road-graph/1.1",
 "schema_version": "1.1",
 "chunk": {
  "id": "+0_+0",
  "ix": 0,
  "iy": 0,
  "size_m": 256.0,
  "bounds": [0.0, 0.0, 256.0, 256.0],
  "halo_m": 48.0,
  "halo_bounds": [-48.0, -48.0, 304.0, 304.0]
 },
 "owned_edge_ids": [25588500791304],
 "halo_edge_ids": [25588500791296],
 "owned_node_ids": [264887534, 386742031],
 "edges": [
  {
   "id": 25588500791296,
   "osm_way_id": 24403096,
   "seg_pos": 0,
   "dir": 0,
   "from": 4206195377,
   "to": 386786303,
   "pair_id": 25588500791297,
   "osm_highway": "residential",
   "one_way": false,
   "length_m": 147.07,
   "centerline": [[-204.5, 49.24, 11.03], [-155.71, 60.66, 11.31], ["..."]],
   "widthL": 2.8,
   "widthR": 2.8,
   "widthL_src": "class_default",
   "widthR_src": "class_default",
   "width_override": null,
   "nominal_lanes": 2,
   "lanes_src": "default",
   "speed_limit_kph": 20,
   "speed_src": "default",
   "surface": "asphalt_good",
   "osm_surface": "asphalt",
   "surface_src": "osm_tag",
   "surface_condition_src": "assumed_good_no_smoothness_tag",
   "slope_pct": 0.8,
   "footpath_l_m": 1.0,
   "footpath_r_m": 1.0,
   "footpath_src": "osm_tag_x_class_default_width",
   "is_alley": false,
   "alley_src": "heuristic",
   "is_link": false,
   "is_roundabout": false,
   "is_bridge": false,
   "is_tunnel": false,
   "osm_layer": 0,
   "clearance_m": 15.0,
   "clearance_src": "osm_maxheight",
   "clearance_review": true,
   "lane_markings": "no",
   "osm_access": {},
   "name": "Avenue 1",
   "class": "local"
  },
  {
   "id": 25588500791304,
   "osm_way_id": 24403096,
   "seg_pos": 4,
   "dir": 0,
   "from": 264887534,
   "to": 386742031,
   "pair_id": 25588500791305,
   "osm_highway": "residential",
   "one_way": false,
   "length_m": 79.1,
   "centerline": [[25.47, 101.34, 12.89], [102.55, 119.09, 12.2], ["..."]],
   "widthL": 2.8,
   "widthR": 2.8,
   "widthL_src": "class_default",
   "widthR_src": "class_default",
   "width_override": null,
   "nominal_lanes": 2,
   "lanes_src": "default",
   "speed_limit_kph": 20,
   "speed_src": "default",
   "surface": "asphalt_good",
   "osm_surface": "asphalt",
   "surface_src": "osm_tag",
   "surface_condition_src": "assumed_good_no_smoothness_tag",
   "slope_pct": -0.87,
   "footpath_l_m": 1.0,
   "footpath_r_m": 1.0,
   "footpath_src": "osm_tag_x_class_default_width",
   "is_alley": false,
   "alley_src": "heuristic",
   "is_link": false,
   "is_roundabout": false,
   "is_bridge": false,
   "is_tunnel": false,
   "osm_layer": 0,
   "clearance_m": 15.0,
   "clearance_src": "osm_maxheight",
   "clearance_review": true,
   "lane_markings": "no",
   "osm_access": {},
   "name": "Avenue 1",
   "class": "local"
  }
 ],
 "nodes": [
  {
   "id": 264887534,
   "x": 25.47,
   "y": 101.34,
   "z": 12.89,
   "kind": "junction",
   "vehicle_degree": 4,
   "control": "uncontrolled",
   "control_src": "default",
   "signal_manned": false,
   "control_direction": null,
   "clip_edge": false,
   "polygon": [[24.03, 95.06], [29.49, 96.3], [31.75, 99.91], ["..."]],
   "polygon_src": "convex_hull_v1",
   "in_edge_ids": [25588500791302, 25588500791305, "..."],
   "out_edge_ids": [25588500791303, 25588500791304, "..."]
  }
 ],
 "restrictions": [],
 "pois": [
  {
   "osm_id": 4580030096,
   "osm_type": "node",
   "type": "bus_stop",
   "subtype": "stop_position",
   "name": "Mirpur Original 10",
   "edge": 563133802348554,
   "edge_opposite": null,
   "s_m": 55.75,
   "side": "left",
   "offset_m": 10.61,
   "snap_quality": "ok",
   "x": -249.79,
   "y": 147.97,
   "tags": {
    "shelter": "no",
    "bench": "no",
    "lit": "yes"
   }
  }
 ],
 "obstacles": []
}
```
Resolved-restriction shape (**taken from a synthetic test run, not real data**): `{"osm_relation_id": 999000001, "type": "restriction", "restriction": "no_left_turn", "except": null, "conditional": false, "from_way": 24402813, "to_way": 650557033, "via": [{"type":"node","ref":6102658630}], "via_node": 6102658630, "from_edge": 25588204044328, "to_edge": 682158491435008, "resolved": true, "unresolved_reason": null}`.

### 9.9 Real counts: Mirpur 10 box (bbox 23.806,90.366,23.812,90.374 + 50 m clip), OSM snapshot 2026-12-03T19:49:17Z (= 2026-12-04 01:49 +06), schema v1.1 re-export
| Item | Count |
|---|---|
| Directed edges / undirected vehicle edges | **591** / 330 (261 two-way pairs + 69 oneway). Matches the v1 pipeline: 330 vehicle edges; 356 graph edges / 276 graph nodes in total, unchanged because the real data has no stop/give_way nodes to split at. |
| Edges by class (directed) | arterial 66, collector 11, local 504, service 10, alley 0 |
| Width source (directed) | `osm_width` 44, `osm_lanes_x_class_lane_width` 126, `class_default` 421 |
| Alley flag (v1.1) | **0** (none from `service=alley`, tagged width ≤ 4.5 m, or authored list). v1 had flagged 10 service edges from class-default width; those flags were removed. |
| Edges with OSM `maxheight` / `clearance_verified=true` / `false` | 57 / **19** / **38** (verified: 4.8 m on primary 15 + tertiary 4; unverified: 2.1 m residential 6, 2.2 m residential 2, 15 m residential 22, 25 m primary 8) |
| Nodes | **260**: 179 junctions (deg >= 3), 33 through, 48 dead ends (23 of them artificial clip ends) |
| Nodes by control | uncontrolled 249, roundabout 9, signal 2, give_way 0, stop 0, police 0 |
| **Junctions (deg >= 3) by control** | **uncontrolled 169, roundabout 8, signal 2, give_way 0, stop 0, police 0** |
| Junction polygons | 180 (179 junctions + 1 roundabout through-node). Mid-edge signals no longer get a polygon. |
| OSM `traffic_signals` nodes (5) | **2 attached** to a downstream junction (`control=signal`, `control_src=inferred_from_signal_node`): node 6578005505 → junction 5988500317 at 8.82 m; node 6247606360 → junction 6292223141 at 9.84 m. **3 stay edge features** because the only downstream junction within 25 m is a roundabout entry (18.52 m manned node 5777604796 → 1553073589; 16.4 m node 6574624311 → 4486376031; 24.42 m node 6577899004 → 3508724253). Approaches are still listed on those roundabout nodes with `control_preserved`; `control` stays `roundabout`. No mid-block-both-ends or pedestrian signals in this box. |
| Restriction relations in OSM (cache) | **2** (`no_right_turn` rel 8820635, `no_straight_on` rel 9060223); **resolved: 0**; **conflicts_with_oneway: 2** (listed in 9.11 and in verify output) |
| `traffic_calming` nodes / ways | **0 / 0** |
| `highway=give_way` / `highway=stop` nodes | **0 / 0** |
| mini_roundabout, level_crossing, barrier median/guard_rail/jersey, `area:highway` | 0, 0, 0, 0 |
| POIs (edge, s, side) | **24** of 24 (0 unsnapped): bus_stop 5, crossing 8, amenity 6, public_transport_other 2, **signal 3** (the unattached approach signals). The previous 21 non-signal POIs are unchanged in kind. |
| Chunks | **17** (256 m, halo 48 m). Largest file 415,879 bytes; `chunk_size_warnings`: none. |
| Obstacles / edge overrides / alley overlay | 0 / 0 / 0 (empty by design) |

**Halo duplication overhead (measured, v1.1 files):** 591 unique directed edges are written as **2,820** edge records across the 17 chunks, i.e. **4.772x**; 2,229 (79.0%) of the records are halo copies. Edge JSON bytes: 571,771 unique vs 2,728,740 written (+377.2%); chunk files total 3,382,872 bytes (3.23 MiB). 134 edges touch more than one chunk. The factor is unchanged from v1 (same geometry rule); file size grew slightly because of new fields. This is one small area; the factor at district scale is **not measured**.

### 9.10 Verification (run for real, `tools/worldgen/verify_road_graph.py`, 40 checks, all pass on the v1.1 export)
The original 28 checks still pass: schema fields and enums present on every edge/node/POI/restriction/chunk (now including `schema_version`, `clearance_verified`, `conflicts_with_oneway`, `signal_approaches`; no `targetSpeed`); `drivingSide=left`; control enum exact; no `police`; unique ids; **the same id is the same record across all chunks**; ownership by midpoint; id packing; pair ids; oneway iff no pair; 3-D centrelines; centreline ends match nodes (2 cm); **halo complete** (0 missing); **boundary-crossing edges: 134 / 134 present in every chunk they touch**; junction polygons valid; **junction polygons present and identical in every chunk they touch: 201 (polygon, chunk) pairs, 0 bad, 16 polygons straddling a boundary**; incident edges present; reference integrity; manifest counts equal file contents.

New v1.1 checks, also run on the real files and passing: `schema_version` present and identical in the manifest and every chunk; mid-edge nodes never have `control=signal`; inferred attachments go to one junction only, on an inbound edge, at ≤ 25 m; a signal node is never attached to two junctions; unattached signals are `type=signal` edge features and are not also inferred-attached; `is_alley` never comes from a class-default width alone; odd OSM `maxheight` values are `clearance_verified=false`; conflicting restrictions are not applied (`resolved=false`) and are listed from `restrictions_all.json`; `chunk_size_warnings` cover any file over ~1 MB (none here); `halo_clip.implemented` is false as documented.

The verifier prints the two conflicting restrictions for a human check:
- relation **8820635** `no_right_turn`, from way 369449941, to way 634639025, via node 4206195379, reason `to_way_has_no_directed_edge_starting_at_via`
- relation **9060223** `no_straight_on`, from way 650555623, to way 634639024, via node 5988500317, reason `from_way_has_no_directed_edge_ending_at_via`

Earlier extra checks (byte-identical re-export, v1 vs v2 snapshot id stability, negative tests, synthetic restriction/stop/give_way/calming/overlay run) were done for v1 and were **not re-run** for v1.1, except the real export + the 40 verifier checks above. Overlay clearance override, alley overlay application, mid-block-both-ends signals, and the >1 MB warning path were not exercised on real (non-empty / over-size) data. Synthetic data is not in `out/`.

### 9.11 Limitations, deviations, not verified
- **Fetch honesty:** the first `fetch.py --extended` run failed on all 9 attempts (overpass-api.de 502; overpass.kumi.systems and overpass.private.coffee returned HTTP 200 with a `runtime error: open64 ... osm3s_osm_base` page). A second run with backoff and two extra mirrors failed 8 more times (api.de 502 x2, kumi error page x2, private.coffee 504 + error page, maps.mail.ru 504, overpass.osm.jp SSL error) and succeeded on attempt 9 via `maps.mail.ru` (snapshot 19:49:17Z). `out/cache/fetch_log_v2.json` holds the second run's attempts only. The v2 snapshot is 21 minutes newer than the v1 cache used for the earlier numbers (nodes 8,465 -> 8,472, ways 1,878 -> 1,882, relations 0 -> 2; highway ways 161 both).
- **Zero counts are measured zeros for this box and snapshot** (the extended query ran successfully): no give_way, stop, traffic_calming, mini_roundabout, level_crossing, median barrier. They are not a statement about Dhaka.
- **Both real restrictions conflict with oneway tags, so 0 resolved, 2 flagged `conflicts_with_oneway`.** Relation 8820635 (`no_right_turn`): the `to` way 634639025 is a oneway that ends at the via node (it flows into it), so no directed edge starts there. Relation 9060223 (`no_straight_on`): the `from` way 650555623 is a oneway that starts at the via node, so no directed edge ends there. They are kept as data only, not applied or inverted, and listed in the verifier output. Whether the mapping is wrong is **unverified on the ground**.
- **Signals (v1.1):** all 5 OSM signal nodes are mid-edge. 2 attach to a downstream junction within 25 m (8.82 m and 9.84 m) and those junctions are `control=signal` with `control_src=inferred_from_signal_node`. The other 3 are within 25 m of a **roundabout** entry (16.4, 18.52, 24.42 m, including the manned signal); `control` stays `roundabout`, and they are exported as edge features plus `signal_approaches` with `control_preserved`. The earlier “192 m” figure for the manned signal was the distance to its nearest *degree-≥3 neighbour along one side*; walking through a short through-node finds the roundabout at 18.52 m. No signal in this box is farther than 25 m from every junction, mid-block between two close junctions, or tagged as a pedestrian signal, so those branches were not exercised on real data.
- Roundabout: 1 ring way; it is oneway clockwise as drawn, consistent with left-hand traffic (computed from the ring's signed area). This is the only LHT geometry check re-run for the v1 contract; the dual-carriageway check is in section 4.
- Junction polygons are convex hulls, not meshes; connectors, conflict points and turn paths are **not exported** (the contract did not ask for them; 06 allows the consumer to compute conflicts). No median/U-turn candidate export in v1 (not in the agreed list; the analysis is in section 3).
- Centrelines are the OSM vertices, not resampled to 5 m. Z comes from the 30 m Copernicus DSM ground estimate (not survey-grade; slope values are indicative only).
- Alley and width values: 421 of 591 directed edges still use `class_default` width, but that no longer sets `is_alley`. `surface_condition` is assumed good. Odd `maxheight` values (15 / 25 / 2.1 / 2.2 m) are kept with `clearance_verified=false`.
- Not tested: other areas, `oneway=-1` ways, via-way restrictions, conditional restrictions, bus-stop snap correctness on the ground (the earlier doubt about the Folpotti Road snap is still not reviewed), halo overhead beyond this box, consumer-side parsing, int64 handling in non-Python consumers (ids are < 2^53 by construction and asserted), a non-empty obstacle/alley overlay, a chunk file over 1 MB, mid-block-both-ends or pedestrian signals, and the clipped-halo emission path (not implemented).
- `fetch.py` was extended (new `--extended` query, validation of mirror responses, honest log); `dow_pipeline.py` and `verify_outputs.py` are unchanged. The v1 cache `raw_overpass.json` and its outputs were not overwritten.

### 9.12 Answers from the Vehicle/Traffic Engineer (accepted in v1.1)
These were consumer-side proposals (Architect / GTA-1 may override). Implemented as follows.

1. **Signals.** Yes: attach to the downstream junction if the signal lies on an inbound edge (or inbound path through degree-2 nodes) within 25 m; `control_src="inferred_from_signal_node"`; one junction only. Farther or mid-block pedestrian signals stay as edge features and do not change control. **Done.** Caveat: when the only downstream junction within 25 m is a `roundabout` (3 of 5 signals in this box, all entries of the Mirpur-10 circle), v1.1 does **not** overwrite `control=roundabout`. Those three are edge features plus `signal_approaches` with `control_preserved`. If the consumer would rather have `control=signal` on a signalised roundabout entry, that is an open follow-up.
2. **Restrictions.** Keep as data only, flag `conflicts_with_oneway`, do not apply or invert, list in verify output. **Done.**
3. **Alleys.** Flag only from `service=alley`, an authored overlay list, or a tagged width ≤ 4.5 m; never from class-default widths. **Done.** Count in this box: **0**.
4. **Connectors.** The consumer will derive connectors and conflict points from the polygons plus `in_edge_ids`/`out_edge_ids`; none are exported. The convex-hull polygons remain coarse for four-way junctions (revisit when intersection meshes exist). **No exporter change.**
5. **Halo size.** 4.8x duplication is acceptable at this size. If a chunk file grows past about 1 MB, send halo edges beyond the first junction as clipped geometry with ids only; keep full geometry for the 48 m of lookahead nearest the chunk. **Warning is implemented; clipped emission is documented and not implemented.** No Mirpur 10 file is near 1 MB (max 415,879 bytes).
6. **Clearance.** Use OSM `maxheight` as `clearance_m` with `clearance_src`; treat the odd values as unverified (`clearance_verified=false`) and do not use them for blocking; the MRT overlay overrides once it has sourced numbers. **Done** for OSM values; overlay override is coded but untested on a non-empty overlay.

`schema_version` is in every chunk and the manifest, as requested.
