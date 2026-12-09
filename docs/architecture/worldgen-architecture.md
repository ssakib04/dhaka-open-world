# World generation architecture (GIS to game)

| Field | Value |
| --- | --- |
| Owner | World Generation Engineer |
| Status | **Proposal / prototype report.** Not an accepted ADR. Engine and CRS decisions remain pending the Chief Architect. |
| Engine | **Unconfirmed.** `TECHNICAL_DECISIONS.md` ADR-0002 (on `main`, commit `813d152`) says no engine is selected. The pipeline and formats below are engine-neutral; section 7 gives a UE5 mapping and alternatives. |
| Prototype | `tools/worldgen/` (Python). Run on the box on 2026-12-04 (Asia/Dhaka). Every number below comes from `out/stats.json` / `out/verify.json` of that run unless marked *estimate* or *unverified*. |
| Data | OpenStreetMap via Overpass. **Contains data from OpenStreetMap contributors, ODbL 1.0.** |

## 0. What was actually run (and what was not)

Run: Overpass fetch, clean, project, road graph, building footprints/heights, tiling, GeoJSON + Parquet output, read-back verification (`verify_outputs.py`), matplotlib preview. Copernicus GLO-30 DEM window read over HTTP.

**Not run / not verified:** anything in a game engine (no engine exists in the repo); streaming, HLOD, PCG, navmesh, traffic or frame-time claims (sections 6-8 are design, not measurement); any area outside the Mirpur 10 test box; ground-truth accuracy of OSM against the real city; the licence terms of the Copernicus DEM (not read).

Prototype area ("Mirpur 10 core"): bbox S,W,N,E = `23.806, 90.366, 23.812, 90.374` (lat/lon), 0.538 km2 (about 0.67 km x 0.82 km), centred on the Mirpur-10 Circle. Features are kept up to 50 m beyond the bbox so edge tiles have context.

Fetch history (honest): `overpass-api.de` returned 502 "at capacity" on first tries; `overpass.kumi.systems` returned HTTP 200 with a runtime-error page (broken backend: `open64 ... osm3s_osm_base`); `overpass.private.coffee` alternated between the same error page and valid JSON. A valid mirror response carried a stale snapshot (2026-05-31). The final dataset is from `overpass-api.de`, snapshot `2026-12-03T19:27:51Z` (retrieved on retry about 01:30 +06 on 2026-12-04). The stale mirror file is kept in `out/cache/` for comparison (it had 1698 buildings vs 1695 now, and no footway edges). Lesson: the fetch stage must retry with backoff, validate that the body is JSON, and record the snapshot timestamp; mirrors can silently serve old data.

## 1. Pipeline stages and data flow

```
 Overpass (OSM)  --fetch-->  raw_overpass.json (cache, never edited)
        |
     clean     drop invalid/degenerate geometry, normalise tags, fill defaults, record *_src provenance
        |
     project   WGS84 -> projected CRS -> subtract integer-metre origin  => local metres (x east, y north, z up)
        |
   road graph  split ways at junction/signal/crossing nodes, edges + nodes, degree/type, layers/bridges, z from DEM
        |
   buildings   footprint polygons, levels->height, base elevation, QA (overlaps)
        |
   tile+write  fixed grid, ownership rule, GeoJSON per tile + Parquet per layer + manifest.json + stats.json
        |
   (engine importer, section 7)  tiles -> splines/meshes/instances, streamed by cell
```

| Stage | Function (`dow_pipeline.py`) | Output |
| --- | --- | --- |
| fetch | `fetch.fetch`, `fetch_dem` | `out/cache/raw_overpass.json`, `dem_cop30_window.tif`, `fetch_log.json` |
| clean | `clean_roads`, `clean_buildings`, `clean_misc` | in-memory records |
| project | `Proj`, `crs_comparison` | local-metre geometry |
| graph | `build_graph`, `Dem` | nodes, edges, QA |
| tile/write | `write_outputs` | `out/tiles_256/*.geojson`, `out/parquet/*.parquet`, `out/manifest.json`, `out/stats.json` |
| verify | `verify_outputs.py` | `out/verify.json` |

Design rules: (1) raw cache is immutable and every run is reproducible from it; (2) every defaulted attribute carries a `*_src` flag (`osm` / `default`, or for buildings `osm_height` / `osm_levels` / `default_type` / `default_area_class`) so engine code and QA can tell data from assumption; (3) the intermediate format contains no engine concepts; (4) all geometry is float64 local metres, quantised to 1 cm only when written.

### Prototype results (real numbers)

| Item | Value |
| --- | --- |
| Raw OSM elements | 8,451 nodes, 1,878 ways, 0 relations (1.15 MB JSON) |
| Road ways kept | 161 (146 vehicle, 15 pedestrian), 0 dropped; 15 trimmed at the clip edge |
| By class | residential 114, primary 16, steps 7, tertiary 6, footway 6, living_street 4, service 4, pedestrian 2, unclassified 1, primary_link 1 |
| Road length (incl. 50 m margin) | 17.77 km vehicle, 0.39 km pedestrian; 15.04 km of vehicle road inside the bbox |
| Graph | 276 nodes, 356 edges |
| Node degree (all modes) | 1: 50 (23 of them are artificial clip-edge ends), 2: 26, 3: 190, 4: 10 |
| Node degree (vehicle only) | 0: 16, 1: 48, 2: 33, 3: 170, 4: 9 (so 179 vehicle intersections: 170 T/Y, 9 four-way; no 5+ way) |
| Signals / crossings / other points | 5 signalised graph nodes, 8 crossing nodes, 5 bus stops, 12 street lamps, 1 barrier node |
| Bridges / layers | 2 bridge ways (Mirpur-10 footbridge), 2 ways with `layer`; 0 same-layer unconnected crossings; 0 grade-separated crossings among graph edges |
| Buildings | 1,695 kept (4 dropped, area under 4 m2); density 3,152/km2; footprint cover 45.0% of the bbox; 0 building:part, 0 relations |
| Building types | yes 1,104; house 497; apartments 54; commercial 11; school 10; residential 3; hospital 3; mosque 3; retail 3; industrial 2; college 2; shed 1; train_station 1; construction 1 |
| Height data | **35 of 1,695 (2.1%)** have `building:levels`, **0** have `height`; 1,660 defaulted (572 by type, 1,088 by footprint area class) |
| Footprint area (m2) | p5 16.1, p25 58.9, median 114.6, p75 161.7, p95 344.8, p99 655.8 |
| Resulting height (m) | p5 3.0, p25 9.0, median 12.0, p75 15.0, p95 20.3 (mostly assumed, see section 5) |
| Small / informal flag (< 40 m2, no tags) | 321 buildings |
| Overlaps | 11 building pairs overlap by more than 0.5 m2; 0 pairs overlap by more than half of the smaller one |
| Areas / lines | 11 areas (park 4, playground 3, meadow, water, wood, pool each 1); 4 lines (2 entrances, 2 metro `railway=subway`) |
| Tiles (256 m) | 17 tile files, 16 with buildings; largest tile 275 buildings / 48 road edges / 158 KB GeoJSON |
| Alternative tile sizes (buildings+edges only) | 128 m: 48 tiles, max 112 bldg/tile; 256 m: 16 tiles, max 275; 512 m: 4 tiles, max 635 |
| Output size | 17 GeoJSON tiles = 1.06 MB; Parquet 6 files = 0.19 MB (buildings 131 KB); whole `out/` 2.0 MB incl. preview/cache |
| Verification | read-back: 0 invalid geometries, 0 buildings outside their owner tile, Parquet row counts equal GeoJSON feature counts |
| Runtime | pipeline 1.26 s total (clean 0.07 s, graph 0.01 s, write 0.13 s, preview 0.7 s); Overpass fetch about 31 s; DEM window 2.2 s (first run only) |

Scale-up *estimates* (linear, **not measured**): the Geo Researcher's own count query on the larger four-area box `23.770,90.352,23.835,90.392` (about 29 km2) returned 84,039 `way[building]` and 4,782 `way[highway]` (files in `/workspace/dow-geo/raw/`, not re-verified by me). That is about 50x my test box, i.e. roughly 52 MB GeoJSON and 9 MB Parquet, and about 0.94 M triangles of plain extruded boxes (about 11 triangles per building at 4.4 vertices per footprint, measured on this sample). Real meshes with facades will be several times larger.

## 2. OSM data model observations for Mirpur 10

- **Buildings are the best-mapped layer; their attributes are not.** Footprints are dense and clean (0 invalid after `make_valid`). But 65% are bare `building=yes`, only 2.1% have levels, none have height, 3.4% have a name, 3.7% an address. Roof shape on 9. The height problem dominates the visual result.
- **Imagery-offset notes.** About 170 buildings carry `note="I am using Imagery Offset..."` with `source="Bing, ESRI, Digital Globe"`. Positions were traced against offset imagery, so absolute position may be shifted a few metres relative to the road network or GPS. Treat relative layout inside the tile as better than absolute position. Unverified on the ground.
- **Roads:** `lanes` on 24/146 vehicle ways (16%), `width` 4/146, `maxspeed` 11/146, `oneway` 25/146 (note that `oneway=no` is absent when unmarked), `sidewalk` 104/146, `surface` 139/146 (asphalt dominant), `lit` 86/146, `name` 84/146 (many have `name:bn` and `name:en`). Lane counts are therefore defaulted on 233 of 330 vehicle edges.
- **Dual carriageways are two separate oneway ways** (Begum Rokeya Sarani, primary, 2-3 lanes each, `sidewalk=left`). There is no median object. The median and any U-turn gaps have to be inferred from the gap between the two centrelines.
- **Mirpur-10 Circle** is a `junction=roundabout` way of 23 nodes, mean radius about 16 m, `maxheight=4.8` (it sits under the metro viaduct), with traffic signals on the approaches (5 signal nodes in the box). Real Dhaka traffic behaviour at it will not match a textbook roundabout.
- **Elevated structures.** Dhaka Metro Line 6 is two ways tagged `railway=subway` **with** `bridge=viaduct` and `layer=2/3` (a tagging quirk: elevated, but tagged subway); the station is a `building=train_station layer=3`. A footbridge (`highway=pedestrian bridge=yes layer=1`) crosses the road. These are the only multi-level features in the box and are exactly where the graph (planar by shared nodes) must honour `layer`. No same-layer crossings without a shared node were found.
- **Mapping edits are live.** Between the mirror snapshot and the fresh one, the box gained footway edges and one `building=construction`. Pin the snapshot timestamp in the manifest (done) and re-fetch deliberately.
- **No elevation in OSM here:** 0 nodes with `ele`.
- **No relations:** 0 multipolygon buildings in the box, but bigger areas will have them (hospitals, campuses). The prototype does not assemble relations yet; it must before scaling.
- **POIs are sparse in this box** (the Geo Researcher's catalogue should be the source of named landmarks; ODbL accepted per GTA-1 decision, real brands/landmarks allowed).

## 3. Coordinate reference

- Local frame: `local = projected - origin`, origin an **integer metre** (so it is exact in JSON and float32 maths), x = east, y = north, z = up, metres. The manifest stores CRS, origin in CRS metres and origin lon/lat.
- Prototype default **EPSG:32646 (UTM 46N)**, origin `(232043, 2635564)` = lon/lat `(90.37, 23.809)`.
- Measured scale distortion over the test box vs the WGS84 geodesic (east-west baseline; north-south is the same to 5 digits):

| CRS | scale | error per km |
| --- | --- | --- |
| EPSG:32646 UTM 46N | 1.000487 | +0.49 m |
| EPSG:9678 Gulshan 303 / BTM | 0.999609 | -0.39 m |
| BTM params on WGS84 (`+proj=tmerc +lon_0=90 +k=0.9996 +x_0=500000 +y_0=-2000000`) | 0.999618 | -0.38 m |

- **Correction to the brief:** EPSG:7767 is *WGS 84 / Maharashtra*, not Bangladesh TM (checked in the PROJ database). The Bangladesh TM codes in this PROJ are EPSG:9678 (Gulshan 303 datum, so it applies a datum shift from WGS84; OSM is WGS84) and ESRI:102953.
- All three are under 0.05% (about 0.5 m per km), irrelevant at gameplay scale. Practical consequence: pick for **tooling and zone safety**. UTM 46N starts at 90 E, so Dhaka (90.4 E) is close to the western zone edge, and a country-wide dataset would span zones 45/46; a Bangladesh TM or a **custom local transverse Mercator centred on the district** (lon_0 about 90.37, k=1, essentially zero distortion over 10 km) avoids that. Recommendation to the Chief Architect for ADR-0005: store source data in WGS84, generate in a local TM (or UTM 46N), record origin and CRS in every manifest. Decision pending.

## 4. Intermediate format (v0.1) spec

Engine-neutral, units metres, local frame of section 3. Two interchangeable encodings: **GeoJSON per tile** (human-diffable, easy debugging) and **Parquet per layer** (compact, columnar, WKB geometry in column `wkb`, tile column for partition pruning). Parquet file metadata carries `dow:crs`, `dow:origin_xy`, `dow:geometry`, `dow:license`. GeoJSON tiles use a legacy named `crs` member `LOCAL:<crs>-<ox>-<oy>`; they are **not RFC 7946 (lon/lat) GeoJSON**, so do not load them into a GIS tool without telling it the CRS.

### Manifest (`out/manifest.json`)
`name`, `format_version`, `generated_utc`, `source{osm_overpass_snapshot, endpoint, attribution, licence_status, dem}`, `bbox_SWNE`, `crs{projected, origin_xy, origin_lonlat, axes}`, `tile{size_m, indexing, ownership}`, `counts{road_edges, graph_nodes, intersections_emitted, buildings, areas, lines, points, tiles}`, `tiles[]{id, ix, iy, bounds[minx,miny,maxx,maxy], file, bytes, counts{layer:n}}`.

### Tiles and ownership
`ix = floor(x/size)`, `iy = floor(y/size)`, `id = f"{ix:+d}_{iy:+d}"`, tile bounds `[ix*size, iy*size, (ix+1)*size, (iy+1)*size]`. Each tile file is a FeatureCollection with `tile{id, ix, iy, size_m, bounds}` and features whose `properties.layer` is one of `road | intersection | building | area | line | point`. **Features are never clipped.** Ownership: a road edge by its midpoint (it also lists `overlaps_tiles`), a building by its centroid, an area by a representative point, a point by position. A loader that wants a feature complete near a tile border must also read the neighbour listed in `overlaps_tiles`; a building may overhang its owner tile by half its size.

### Layer schemas (property: type, meaning)
- **road** (LineString, one graph edge): `way_id`, `u`,`v` (OSM node ids = graph node ids), `hw` (OSM highway value), `mode` (`vehicle|ped`), `oneway` (geometry is stored in travel direction; `oneway=-1` is flipped at clean time), `name`, `name_bn`, `surface`, `lit`, `sidewalk` (raw OSM), `osm_layer` (int), `bridge`, `tunnel`, `roundabout`, `lanes`, `lane_width` m, `width` m (carriageway), `maxspeed` km/h, `sidewalk_width` m (total of both sides, 0 if unknown/none), `length` m, `z_u`,`z_v` m, `slope_pct`, `lanes_src`/`width_src`/`maxspeed_src` (`osm|default`), `tile`, `overlaps_tiles`.
- **intersection** (Point, graph node that is a junction, dead end, signal or crossing; plain degree-2 nodes are not emitted): `id`, `degree`, `vehicle_degree`, `kind` (`dead_end|through|junction`), `clip_edge` (artificial end made by clipping, not a real dead end), `signalized`, `crossing`, `crossing_kind`, `z` (ground estimate), `dsm_z` (raw DSM sample), `tile`.
- **building** (Polygon, counter-clockwise exterior, no holes yet): `id` (OSM way id), `btype`, `part`, `area` m2, `levels`, `height` m, `min_height` m, `height_src` (`osm_height|osm_levels|default_type|default_area_class`), `informal` (small untagged footprint), `base_z`, `name`, `amenity`, `roof_shape`, `material`, `has_addr`, `tile`.
- **area** (Polygon): `kind` (`landuse|natural|leisure`), `value`, `area`, `name`. **line**: `kind` (`waterway|barrier|railway`), `value`, `length`, `tags`. **point**: `kind` (`traffic_signals|crossing|bus_stop|stop|street_lamp|barrier`), `value`, `tags`.
- Stable ids are OSM ids (way/node). Edge identity is `(way_id, u, v)`; if a way is later re-split, ids stay stable per node pair.

Defaults (all *assumptions to be calibrated*, in `ROAD_DEF`, `LEVEL_H`, `LEVEL_DEFAULT`): lanes by class (primary 4 two-way / 2 one-way; secondary 2; tertiary 2/1; residential 2/1; service 1), lane width 3.3 / 3.2 / 3.0 / 2.8 / 2.5 m, maxspeed 40 / 40 / 30 / 20 / 15 km/h, floor height 3.0 m (residential) to 3.5 m (commercial) to 4.5 m (mosque, industrial). Dhaka's real lane widths and speeds have not been surveyed; these values are placeholders.

## 5. Roads and intersections

**Graph build.** Ways are split at every node shared by two or more ways, at way ends, and at signal and crossing nodes, giving 356 edges and 276 nodes in the box. Node `kind` comes from degree; vehicle intersections come from the vehicle-only degree, so a footway that meets a road does not make a "road intersection" but does create a pedestrian junction. `layer`/`bridge`/`tunnel` are kept per edge; connectivity is purely by shared OSM nodes, so a flyover that crosses a road without a shared node is correctly not connected. QA found 0 geometric crossings without a shared node on the same layer (a mapping-error detector that should stay in CI).

**Graph to splines and lanes (engine side).** Each edge becomes one centreline spline (resample at about 2-5 m, or fit Catmull-Rom/arc segments, keep the original vertices as control points). Lanes are offsets of the centreline: carriageway width = `width` (or `lanes x lane_width`); for a two-way road, half each side; for a oneway edge, all lanes in the stored direction. Add sidewalk strips from `sidewalk` and `sidewalk_width`. Dual carriageways stay two splines; a median strip is generated where two oneway edges of the same name run parallel within a threshold.

**Intersection meshes.** At each junction node, take incident edges ordered by bearing, clip each edge back by about half the widest incident width plus a corner radius, and join the clipped carriageway outlines into one patch (corner fillets from the adjacent edges' outer lanes). Degree 3 (170 in the box) and 4 (9) cover everything seen; 5+ and the roundabout are special cases: the roundabout is a closed oneway ring (about 16 m radius, 2-3 lanes) with spoke clipping, not a generic junction. Pure degree-2 nodes with changing attributes become lane-count/width transitions (tapers).

**Signals and crossings.** `signalized` nodes carry the signal head placement; stop line positions come from clipping distance on each approach; phases are not in OSM and must be authored (5 signals in the box). `crossing` nodes (8) become zebra/refuge markings across the carriageway; `crossing_kind` (`uncontrolled|unmarked|traffic_signals`) selects the visual. In Dhaka, informal crossing is the norm, so crossing nodes should feed pedestrian AI as "preferred crossing point", not as a hard rule.

**Elevation.** Sources: (a) OSM `ele`: 0 nodes here, unusable; (b) **Copernicus GLO-30 (30 m)**, read as a COG window over HTTP (no download of the full tile) and cached; (c) SRTM 1 arc-second (also reachable on the box). **What I did:** sample Copernicus at graph nodes. Important finding: GLO-30 is a *DSM*, it includes roofs and trees: the raw window ranges 5.7 to 28.4 m over a city that is almost flat. I derive a "ground" estimate with a 5th-percentile filter over about 330 m plus smoothing, giving node ground z of 6.6 to 13.5 m and edge slopes of at most 3.3% (0 edges over 8%). That ground estimate is **not trustworthy to metres in dense blocks** and I would not use it for road grade. A check against the 35 tagged-level buildings showed no usable relation: Pearson r = -0.04 between (DSM minus ground) and OSM-level height (mean 6.3 m vs 15.5 m). So the 30 m DSM cannot be used to infer building heights either. Recommended: treat Dhaka as nearly flat (smooth low-order surface from DTM, or a constant plus gentle trend), author vertical profiles explicitly for the Metro viaduct, footbridges and any underpass, and, if terrain matters, evaluate a bare-earth DTM (for example FABDEM; its licence is believed to be non-commercial, **unverified, check before any use**). Bridges: z interpolated between the two end nodes, deck height from `layer`.

## 6. Buildings

**Extrusion.** Footprint polygon (CCW) extruded from `base_z + min_height` to `base_z + height`; walls from vertex pairs, roof from ear-clipping or a straight-skeleton for `roof_shape` (gabled/hipped only where tagged, 9 buildings), flat roofs with a parapet otherwise (typical for Dhaka RCC buildings). A 1,695-building box has 7,491 footprint vertices (mean 4.4, max 26).

**Level to height.** `height` tag wins; else `building:levels x floor_height(type) (+ roof levels)`; else default by type, else by footprint area class (assumption: under 40 m2 = 1 level and flagged `informal`; 40-150 m2 = 3-5 levels; over 150 m2 = 4-7, deterministic per OSM id so results are stable between runs). The empirical distribution of the 35 tagged buildings (levels 1 to 10, mode 5) is the only local evidence and agrees roughly with that range, but it is 2% of the buildings. Every default is flagged by `height_src` so it can be overridden by a better source: the Geo Researcher's catalogue, imagery-derived heights, or an editor-authored override table keyed by OSM id (recommended, small and git-friendly).

**Procedural variation hooks.** Seed = OSM id. Per building the engine importer gets `btype`, `levels`, `height`, `area`, `informal`, `has_addr`, `name`, `roof_shape`, `material`: pick a facade kit by `btype` and district, vary colour/trim/balcony and rooftop clutter (water tanks, antennas, laundry, rooftop sheds) by seed; shop-front ground floors for `retail|commercial` and for streets with many `building=yes` on primary roads. Real brands and landmarks are allowed (project decision), so named buildings (hospitals, mosques, the Metro station) can be hero assets matched by `name`/`amenity`.

**Missing and bad data.** No height: default as above. Overlaps (11 pairs over 0.5 m2): resolve by clipping the later footprint or by tolerating z-fight avoidance with a tiny height offset. Imagery-offset: do not snap buildings to road edges. Footprints under 4 m2 are dropped (4). `building:part` and multipolygon relations: not present in this box, must be supported before the full district. Setback: road width is carriageway only, so a building footprint can overlap the sidewalk strip; clip sidewalk to the footprint edge.

**Dhaka-specific.** Density 3,152 buildings/km2, 45% footprint cover in this box, very little set-back, narrow lanes and alleys (lane widths default 2.5-2.8 m for residential/living streets), mixed informal structures (321 small footprints flagged `informal`: tin sheds, shops, kiosks, which should map to a separate low-poly kit, not 1-level concrete boxes), overhead cables, rooftop clutter, and an elevated Metro viaduct over the main road. These need an authored "kit" layer and decals rather than geometry from OSM alone; OSM footprints give the layout but not the streetscape. Informal street furniture (vendors, rickshaw stands) is not in OSM at all and should come from a hand-authored overlay layer keyed to road edges (the prototype already carries `lit`, `sidewalk`, `bus_stop`, `street_lamp`).

## 7. Streaming plan

**Tile size.** Default 256 m, chosen from measured density: 256 m tiles hold at most 275 buildings and 48 road edges (Mirpur 10 core); 128 m gives 112 / 41 and 48 tiles for the box; 512 m gives 635 and 4. 256 m keeps a worst-case tile at about 160 KB of GeoJSON and a few hundred instances, and the four-area district (about 29 km2) would be roughly 450 tiles *(estimate)*. Tile size is a manifest parameter, so 128 or 512 can be generated without code changes.

**UE5 mapping (if UE5 is chosen).** The prototype's tiles are the input unit; the engine importer is outside this folder.
- World Partition grid: runtime cell size should be a divisor or small multiple of the tile (the recent default cell is 128 m, **unverified for the version we would pin**): a 256 m tile = a 2 x 2 block of 128 m cells, or set cell size = 256 m. One tile = one importer job = actors tagged with the tile id.
- Coordinates: x east to UE X, y north to **-Y** (UE is left-handed, Z up), metres to centimetres (x100). UE5 large world coordinates (double precision) allow the whole district in one world; the local origin still needs to be recorded as the georeference.
- Data Layers: separate layers for `Roads`, `Buildings`, `Props` (street lamps, bus stops, signals), `Vegetation/Areas`, and `Gameplay` (crossing points, navigation hints) so they can stream with different ranges, and so editor-only layers (debug overlays, `informal` markers) are not cooked.
- Buildings: Hierarchical Instanced Static Mesh for repeated modules, or a per-tile merged mesh for far LOD; HLOD at tile level (one merged proxy per tile for distance). Roads: spline meshes per edge, with intersection patches as separate mesh actors; no per-lane actors.
- **PCG graphs vs editor-time generation:** an **editor-time (offline) bake from these tiles is the recommended default**: it is deterministic, lets us hand-fix hero streets, produces cookable actors for World Partition and avoids runtime generation hitches. PCG is a good fit for the *secondary* layers where randomness is wanted (facade variation, rooftop clutter, vegetation, street props), driven by the tile Parquet/GeoJSON as input points and polygons. Runtime generation is not recommended for roads/buildings in the first milestone. *(Design only; no engine run.)*
- Navmesh and traffic: build traffic lanes from the road graph directly (not from render meshes); pedestrian navmesh per tile with tile-border overlap for streaming (the `overlaps_tiles` and no-clipping rule exist for this).

**If another engine is chosen.** The same tiles are the unit; only the importer changes.
- *Unity:* tiles as scenes or Addressables groups loaded additively, SubScenes with the Entities/GPU-instancing for buildings, floating-origin shifting (needs a camera-relative origin because of float32), HLOD via LODGroups or the HLOD package.
- *Godot:* one scene per tile, loaded in threads with `ResourceLoader`, `MultiMeshInstance3D` for buildings, floating-origin shifting (single precision by default; a double-precision build is possible but is not a default); fewer built-in streaming tools, so more custom code.
- *Custom engine:* the Parquet files are directly memory-mappable, the manifest is the index. Highest control, highest cost; not recommended for a prototype.
These are my design notes, not tested; the architect chooses.

## 8. Performance risks and mitigations

| Risk | Evidence / reasoning | Mitigation |
| --- | --- | --- |
| Very dense buildings, draw calls | 3,152 buildings/km2, up to 275 per 256 m tile; about 84k in the four-area box (Geo Researcher count) | Instanced facade modules, atlas materials, merged far LODs, HLOD per tile, cap draw distance of small buildings, flag `informal` shapes for a cheap kit |
| Triangle/vertex budget | about 11 tris/building for plain boxes (measured vertex mean 4.4); facades multiply it | LOD0 only near player; nanite-like or impostor LODs; strip hidden faces on shared walls (much of the density is wall-to-wall) |
| Navmesh / traffic graph size | the box has 356 edges; the four-area district has about 4.8k highway ways *(Geo Researcher count)* so roughly 10k+ edges | Tile-based navmesh with streaming; traffic graph is separate, in memory as arrays, simulated only near player |
| Memory | whole-district raw tile data is small (about 9 MB Parquet *estimate*), runtime meshes are the cost | Stream by tile; unload beyond a ring; share meshes/materials across the district |
| Build / import time | prototype pipeline is 1.3 s; import time in an engine is unmeasured | Incremental per-tile import keyed by a content hash of the tile; parallel tile workers |
| Floating-point origin / large world | Local metres keep prototype coordinates under about 1 km; district about 7 km x 4 km | Keep the manifest origin; UE5 LWC or floating origin elsewhere; never put UTM-sized values in float32 |
| Missing height data | 98% of buildings defaulted | Provenance flag, override table, avoid over-claiming accuracy in credits and docs |
| Source data drift | live OSM edits; stale mirrors observed | Pin snapshot timestamp in manifest; fetch retry/validate; periodic diff in CI |
| Elevation errors | DSM not ground | Do not use 30 m DSM for road grade; hand-authored profiles |
| Roundabout / flyover geometry | multi-level structures only partly mapped | Special-case them as authored assets |
| Fetch reliability | Overpass 502s and broken mirrors seen | Cache raw, retry with backoff, validate JSON, prefer a pinned extract (e.g. Geofabrik/BBBike) for repeatable CI |

No frame-time, memory or draw-call figure is claimed: there is no engine build to measure, consistent with `PERFORMANCE-BUDGET.md` (all numbers there are proposals).

## 9. Licensing and provenance

- OpenStreetMap data is ODbL 1.0. Required attribution text: **"Contains data from OpenStreetMap contributors, ODbL"** (credits screen, tile manifest field `source.attribution`, Parquet metadata `dow:license`, and the preview image all carry it). Share-alike applies to a *derived database* if it is publicly used: the processed tiles/graph are such a database, so the derived tile data (not the game as a whole, in the usual reading; **not legal advice**) must be offered under ODbL if distributed; the design keeps it as a separable data package. Original game code and art are not affected by the share-alike term under the usual interpretation of "produced works".
- **Status:** ODbL acceptance and the real brands/landmarks policy are recorded as decisions by GTA-1/Sakib (message of 2026-12-04). The Geo Researcher's boundary/extent confirmation for the four-area district and the `ASSET_SOURCES_AND_LICENSES.md` rows for (a) OSM Overpass extract and (b) Copernicus GLO-30 (the DEM licence terms were **not read** by me) are still needed before any derived data is committed.
- Generated artifacts (raw JSON, DEM, tiles, Parquet, previews) stay out of git (decision). They are produced into `out/` which is gitignored; only code, docs and small override tables are committed; large data via Git LFS within free limits if ever needed.
- Repo ownership: `AGENT_RESPONSIBILITIES.md` gives the World Generation Engineer `tools/worldgen/` only. This document is in `docs/architecture/` because that directory is the Chief Architect's defined location for working notes on system boundaries, data flow, and runtime structure (`docs/architecture/README.md`). No other file in that directory was edited. The Chief Architect owns this path and should review the placement.

## 10. Open questions

1. Engine (ADR-0002 says none yet). The importer, tile size/cell mapping and Data Layer plan depend on it.
2. CRS and origin (ADR-0005): UTM 46N, BTM, or a custom local TM; and who owns the origin definition.
3. Opening-district boundary and extents from the Geo Researcher; the prototype used a 0.54 km2 test box only.
4. Building height strategy: accept defaults for the prototype, or fund a source (imagery estimates, field survey, community tagging).
5. Elevation: flat plus authored structures vs a bare-earth DTM, and the DEM licence.
6. Multipolygon/`building:part` support and hole handling are not implemented yet.
7. Dual carriageway/median and intersection-mesh algorithms are designed here but not implemented even in prototype form.
8. Whether prototype outputs may be committed (current rule: no; only code/docs).
