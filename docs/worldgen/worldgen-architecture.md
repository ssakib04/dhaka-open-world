# World generation architecture (GIS to game)

| Field | Value |
| --- | --- |
| Owner | World Generation Engineer |
| Status | **Prototype report + planning baseline**, updated 2026-12-04 (Asia/Dhaka) after the Chief Architect's written answers. Not itself an accepted ADR. |
| Engine | **Godot 4.7.x**, approved by the Owner **pending spike S-0** (ADR-001, Accepted-by-Owner pending S-0, at architecture commit `57b2845`). The exact Godot patch is pinned at S-0. UE5 is a conditional alternative only (see §7.4). |
| Runtime split | C++20 engine-free libs (`libs/dow_roadgraph`, `libs/dow_tile`) + GDExtension (`godot-cpp`) in `extensions/world`, typed GDScript glue in `game/modules/world`. **No C#.** C++ skeletons are held until S-0 pins the engine (Architect confirmation, 2026-12-04). |
| Prototype | `tools/worldgen/` (Python). Run on the box on 2026-12-04 (Asia/Dhaka). Every number in §§0–6 comes from `out/stats.json` / `out/verify.json` of that run unless marked *estimate* or *unverified*. |
| Data | OpenStreetMap via Overpass. **Contains data from OpenStreetMap contributors, ODbL 1.0.** |

This document lives at `docs/worldgen/worldgen-architecture.md` (Architect-assigned path). The road-graph contract is in `docs/worldgen/road-graph-export-feasibility.md` §9. A tiny real fixture is under `data/fixtures/worldgen/`.

## 0. What was actually run (and what was not)

Run: Overpass fetch, clean, project, road graph, building footprints/heights, tiling, GeoJSON + Parquet output, read-back verification (`verify_outputs.py`), matplotlib preview. Copernicus GLO-30 DEM window read over HTTP.

**Not run / not verified:** anything in a game engine (no Godot project or importer exists in this tree yet; S-0 has not been run); streaming, HLOD, navmesh, traffic or frame-time claims (sections 6–8 include design, not measurement); any area outside the Mirpur 10 test box; ground-truth accuracy of OSM against the real city; the licence terms of the Copernicus DEM (not read).

Prototype area ("Mirpur 10 core"): bbox S,W,N,E = `23.806, 90.366, 23.812, 90.374` (lat/lon), 0.538 km2 (about 0.67 km x 0.82 km), centred on the Mirpur-10 Circle. Features are kept up to 50 m beyond the bbox so edge tiles have context.

Fetch history (honest): `overpass-api.de` returned 502 "at capacity" on first tries; `overpass.kumi.systems` returned HTTP 200 with a runtime-error page (broken backend: `open64 ... osm3s_osm_base`); `overpass.private.coffee` alternated between the same error page and valid JSON. A valid mirror response carried a stale snapshot (2026-05-31). The final dataset is from `overpass-api.de`, snapshot `2026-12-03T19:27:51Z` (retrieved on retry about 01:30 +06 on 2026-12-04). The stale mirror file is kept in `out/cache/` for comparison (it had 1698 buildings vs 1695 now, and no footway edges). Lesson: the fetch stage must retry with backoff, validate that the body is JSON, and record the snapshot timestamp; mirrors can silently serve old data.

## 1. Pipeline stages and data flow

```
 Overpass (OSM)  --fetch-->  raw_overpass.json (cache, never edited)
        |
     clean     drop invalid/degenerate geometry, normalise tags, fill defaults, record *_src provenance
        |
     project   WGS84 -> EPSG:32646 -> subtract integer-metre origin  => local metres (x east, y north, z up)
        |
   road graph  split ways at junction/signal/crossing nodes, edges + nodes, degree/type, layers/bridges, z from DEM
        |
   buildings   footprint polygons, levels->height, base elevation, QA (overlaps)
        |
   tile+write  fixed 256 m grid, ownership rule, GeoJSON per tile + Parquet per layer + manifest.json + stats.json
        |
   (planned)   bake source tiles -> data/tiles/ (tile-local float32 + float64 tile origin);
               Godot importer in game/modules/world + streamer in extensions/world (after S-0)
```

| Stage | Function (`dow_pipeline.py`) | Output |
| --- | --- | --- |
| fetch | `fetch.fetch`, `fetch_dem` | `out/cache/raw_overpass.json`, `dem_cop30_window.tif`, `fetch_log.json` |
| clean | `clean_roads`, `clean_buildings`, `clean_misc` | in-memory records |
| project | `Proj`, `crs_comparison` | local-metre geometry |
| graph | `build_graph`, `Dem` | nodes, edges, QA |
| tile/write | `write_outputs` | `out/tiles_256/*.geojson`, `out/parquet/*.parquet`, `out/manifest.json`, `out/stats.json` |
| verify | `verify_outputs.py` | `out/verify.json` |
| road-graph export | `road_graph_export.py` | `out/road_graph/chunk_<id>.json`, `graph_manifest.json` (`dow-road-graph/1.1`) |

Design rules: (1) raw cache is immutable and every run is reproducible from it; (2) every defaulted attribute carries a `*_src` flag (`osm` / `default`, or for buildings `osm_height` / `osm_levels` / `default_type` / `default_area_class`) so engine code and QA can tell data from assumption; (3) the intermediate / source-tile format contains no engine concepts; (4) source geometry is float64 local metres, quantised to 1 cm only when written.

The Python tools currently fetch OSM themselves. The intended production input is the Geo Researcher's `data/geo` (ADR-003); coding standards restrict network access to `tools/geo`. Until that data lands, the cached Overpass extract remains the prototype source.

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
| Resulting height (m) | p5 3.0, p25 9.0, median 12.0, p75 15.0, p95 20.3 (mostly assumed, see section 6) |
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
- **Mirpur-10 Circle** is a `junction=roundabout` way of 23 nodes, mean radius about 16 m, `maxheight=4.8` (it sits under the metro viaduct), with traffic signals on the approaches (5 signal nodes in the box). Real Dhaka traffic behaviour at it will not match a textbook roundabout. The Vehicle/Traffic Engineer's consumer rule (2026-12-04): keep `control=roundabout` on the junction and keep approach signals as edge features (`kind=signal`, edge, s). Only a signal that controls the whole junction becomes `control=signal`.
- **Elevated structures.** Dhaka Metro Line 6 is two ways tagged `railway=subway` **with** `bridge=viaduct` and `layer=2/3` (a tagging quirk: elevated, but tagged subway); the station is a `building=train_station layer=3`. A footbridge (`highway=pedestrian bridge=yes layer=1`) crosses the road. These are the only multi-level features in the box and are exactly where the graph (planar by shared nodes) must honour `layer`. No same-layer crossings without a shared node were found.
- **Mapping edits are live.** Between the mirror snapshot and the fresh one, the box gained footway edges and one `building=construction`. Pin the snapshot timestamp in the manifest (done) and re-fetch deliberately.
- **No elevation in OSM here:** 0 nodes with `ele`.
- **No relations:** 0 multipolygon buildings in the box, but bigger areas will have them (hospitals, campuses). The prototype does not assemble relations yet; it must before scaling.
- **POIs are sparse in this box** (the Geo Researcher's catalogue should be the source of named landmarks; ODbL accepted per GTA-1 / Owner decision, real brands/landmarks allowed).

## 3. Coordinate reference (contract frame)

**Decision (Chief Architect, written answers 2026-12-04, to be recorded in a later `feature/architecture` docs commit; SHA not yet received):**

- Source CRS: WGS84 (EPSG:4326).
- **Contract frame:** local metres = **EPSG:32646 (UTM 46N) minus an integer-metre origin** taken from the world manifest. Axes **X = east, Y = north, Z = up**, **float64** in source data and in the engine-free libs.
- This is a **grid frame, not a true ENU tangent plane**. The Architect's rough figure is about 1° of rotation and about 0.05% of scale versus true ENU at the prototype origin; that is accepted as irrelevant for gameplay. Worldgen's own earlier measurement of UTM 46N scale over the test box versus the WGS84 geodesic was 1.000487 (about +0.49 m/km).
- Lat/lon conversion goes through **`DowCoord`** with the manifest origin. There is no Geo-Researcher dependency to adopt this frame. The prototype origin is `(232043, 2635564)` = lon/lat `(90.37, 23.809)`, recorded in `out/manifest.json`.
- Godot's Y-up, −Z-forward, single-precision space is produced **only** in `DowCoord`. Source tiles and road-graph files stay Z-up float64.
- At bake, geometry is stored in **tile-local float32 with a float64 tile origin**, so the 8,192 m single-precision caution **never applies to stored baked data**. Milestone 2 is about 1 km² and never gets near that limit in world space either.

ADR numbering (so the older worldgen text is not misread): at architecture commit `57b2845`, **ADR-007** still *proposes* a true ENU tangent plane; **ADR-005** is authoring rules, not CRS. The answers above are the planning baseline for worldgen and supersede that ENU wording for our data. They have not yet appeared as a new ADR SHA.

The origin is an **integer metre** so it is exact in JSON and in float32 maths. The manifest stores CRS, origin in CRS metres, and origin lon/lat.

Historical comparison (measured on the prototype box; not a live choice):

| CRS | scale | error per km |
| --- | --- | --- |
| EPSG:32646 UTM 46N (the contract frame) | 1.000487 | +0.49 m |
| EPSG:9678 Gulshan 303 / BTM | 0.999609 | -0.39 m |
| BTM params on WGS84 (`+proj=tmerc +lon_0=90 +k=0.9996 +x_0=500000 +y_0=-2000000`) | 0.999618 | -0.38 m |

EPSG:7767 is *WGS 84 / Maharashtra*, not Bangladesh TM (checked in the PROJ database). UTM 46N starts at 90 E, so Dhaka (90.4 E) is close to the western zone edge; a country-wide dataset would span zones 45/46. That is a future concern, not a contract change.

## 4. Intermediate format (v0.1) spec

Engine-neutral source data, units metres, contract frame of section 3. Two interchangeable encodings for the prototype: **GeoJSON per tile** (human-diffable, easy debugging) and **Parquet per layer** (compact, columnar, WKB geometry in column `wkb`, tile column for partition pruning). Parquet is a gitignored debug/analytics sidecar; the official generated forms are JSON / GeoJSON. Parquet file metadata carries `dow:crs`, `dow:origin_xy`, `dow:geometry`, `dow:license`. GeoJSON tiles use a legacy named `crs` member `LOCAL:<crs>-<ox>-<oy>`; they are **not RFC 7946 (lon/lat) GeoJSON**, so do not load them into a GIS tool without telling it the CRS.

**Paths (Architect, 2026-12-04):**

- Source tiles stay in `out/tiles_256/tile_+0_+0.geojson` (gitignored). Soft cap: **2 MB** per source tile.
- Baked tiles go in `data/tiles/`. Only tiny fixtures are committed; generated baked tiles are not.
- Tile ids use the existing format `+0_+0` (signed `ix`/`iy` with an explicit sign), which replaces the earlier Architect sketch `t_{ix}_{iy}`.
- A tiny road-graph + source-tile fixture (≤ 200 KB total) lives at `data/fixtures/worldgen/` for schema validation.

### Manifest (`out/manifest.json`)

`name`, `format_version`, `generated_utc`, `source{osm_overpass_snapshot, endpoint, attribution, licence_status, dem}`, `bbox_SWNE`, `crs{projected, origin_xy, origin_lonlat, axes}`, `tile{size_m, indexing, ownership}`, `counts{road_edges, graph_nodes, intersections_emitted, buildings, areas, lines, points, tiles}`, `tiles[]{id, ix, iy, bounds[minx,miny,maxx,maxy], file, bytes, counts{layer:n}}`.

### Tiles and ownership

`ix = floor(x/size)`, `iy = floor(y/size)`, `id = f"{ix:+d}_{iy:+d}"`, tile bounds `[ix*size, iy*size, (ix+1)*size, (iy+1)*size]`. Each source tile file is a FeatureCollection with `tile{id, ix, iy, size_m, bounds}` and features whose `properties.layer` is one of `road | intersection | building | area | line | point`. **Features are never clipped at source** (Architect confirmation). Ownership: a road edge by its midpoint (it also lists `overlaps_tiles`), a building by its centroid, an area by a representative point, a point by position. A loader that wants a feature complete near a tile border must also read the neighbour listed in `overlaps_tiles`; a building may overhang its owner tile by half its size. Long features (the MRT Line 6 ways in this box extend to about ±4 km in Y) stay whole in the source tile that owns them.

### Layer schemas (property: type, meaning)

Unchanged from the prototype; see the GeoJSON properties in `out/tiles_256/` and the field list in the previous revision of this section as implemented by `dow_pipeline.py`. Road-graph fields are defined by `dow-road-graph/1.1` in `docs/worldgen/road-graph-export-feasibility.md` §9 — that schema **is the contract**. The Architect's earlier INTEGRATION_GUIDELINES v0 RoadGraph sketch is **superseded**.

## 5. Roads and intersections

**Graph build.** Ways are split at every node shared by two or more ways, at way ends, and at signal and crossing nodes, giving 356 edges and 276 nodes in the box. Node `kind` comes from degree; vehicle intersections come from the vehicle-only degree, so a footway that meets a road does not make a "road intersection" but does create a pedestrian junction. `layer`/`bridge`/`tunnel` are kept per edge; connectivity is purely by shared OSM nodes, so a flyover that crosses a road without a shared node is correctly not connected. QA found 0 geometric crossings without a shared node on the same layer (a mapping-error detector that should stay in CI).

**Graph to splines and lanes (engine side, design only).** Each edge becomes one centreline spline (resample at about 2-5 m, or fit Catmull-Rom/arc segments, keep the original vertices as control points). Lanes are offsets of the centreline: carriageway width = `width` (or `lanes x lane_width`); for a two-way road, half each side; for a oneway edge, all lanes in the stored direction. Add sidewalk strips from `sidewalk` and `sidewalk_width`. Dual carriageways stay two splines; a median strip is generated where two oneway edges of the same name run parallel within a threshold. Traffic itself consumes `dow-road-graph/1.1` (directed edges, `widthL`/`widthR`, left-hand `drivingSide`), not the render mesh.

**Intersection meshes.** At each junction node, take incident edges ordered by bearing, clip each edge back by about half the widest incident width plus a corner radius, and join the clipped carriageway outlines into one patch (corner fillets from the adjacent edges' outer lanes). Degree 3 (170 in the box) and 4 (9) cover everything seen; 5+ and the roundabout are special cases: the roundabout is a closed oneway ring (about 16 m radius, 2-3 lanes) with spoke clipping, not a generic junction. Pure degree-2 nodes with changing attributes become lane-count/width transitions (tapers). **Not implemented** in the prototype.

**Signals and crossings.** `signalized` nodes carry the signal head placement; stop line positions come from clipping distance on each approach; phases are not in OSM and must be authored (5 signals in the box). `crossing` nodes (8) become zebra/refuge markings across the carriageway; `crossing_kind` (`uncontrolled|unmarked|traffic_signals`) selects the visual. In Dhaka, informal crossing is the norm, so crossing nodes should feed pedestrian AI as "preferred crossing point", not as a hard rule. Roundabout-entry signals: see §2.

**Elevation.** Sources: (a) OSM `ele`: 0 nodes here, unusable; (b) **Copernicus GLO-30 (30 m)**, read as a COG window over HTTP (no download of the full tile) and cached; (c) SRTM 1 arc-second (also reachable on the box). **What I did:** sample Copernicus at graph nodes. Important finding: GLO-30 is a *DSM*, it includes roofs and trees: the raw window ranges 5.7 to 28.4 m over a city that is almost flat. I derive a "ground" estimate with a 5th-percentile filter over about 330 m plus smoothing, giving node ground z of 6.6 to 13.5 m and edge slopes of at most 3.3% (0 edges over 8%). That ground estimate is **not trustworthy to metres in dense blocks** and I would not use it for road grade. A check against the 35 tagged-level buildings showed no usable relation: Pearson r = -0.04 between (DSM minus ground) and OSM-level height (mean 6.3 m vs 15.5 m). So the 30 m DSM cannot be used to infer building heights either. Recommended: treat Dhaka as nearly flat (smooth low-order surface from DTM, or a constant plus gentle trend), author vertical profiles explicitly for the Metro viaduct, footbridges and any underpass, and, if terrain matters, evaluate a bare-earth DTM (for example FABDEM; its licence is believed to be non-commercial, **unverified, check before any use**). Bridges: z interpolated between the two end nodes, deck height from `layer`.

## 6. Buildings

**Extrusion.** Footprint polygon (CCW) extruded from `base_z + min_height` to `base_z + height`; walls from vertex pairs, roof from ear-clipping or a straight-skeleton for `roof_shape` (gabled/hipped only where tagged, 9 buildings), flat roofs with a parapet otherwise (typical for Dhaka RCC buildings). A 1,695-building box has 7,491 footprint vertices (mean 4.4, max 26).

**Level to height.** `height` tag wins; else `building:levels x floor_height(type) (+ roof levels)`; else default by type, else by footprint area class (assumption: under 40 m2 = 1 level and flagged `informal`; 40-150 m2 = 3-5 levels; over 150 m2 = 4-7, deterministic per OSM id so results are stable between runs). The empirical distribution of the 35 tagged buildings (levels 1 to 10, mode 5) is the only local evidence and agrees roughly with that range, but it is 2% of the buildings. Every default is flagged by `height_src` so it can be overridden by a better source: the Geo Researcher's catalogue, imagery-derived heights, or an editor-authored override table keyed by OSM id (recommended, small and git-friendly).

**Procedural variation hooks.** Seed = OSM id. Per building the importer gets `btype`, `levels`, `height`, `area`, `informal`, `has_addr`, `name`, `roof_shape`, `material`: pick a facade kit by `btype` and district, vary colour/trim/balcony and rooftop clutter (water tanks, antennas, laundry, rooftop sheds) by seed; shop-front ground floors for `retail|commercial` and for streets with many `building=yes` on primary roads. Real brands and landmarks are allowed (Owner decision), so named buildings (hospitals, mosques, the Metro station) can be hero assets matched by `name`/`amenity`. Until Environment Art's `registry.json` exists, a grey-box kit is the fallback (INTEGRATION_GUIDELINES).

**Missing and bad data.** No height: default as above. Overlaps (11 pairs over 0.5 m2): resolve by clipping the later footprint or by tolerating z-fight avoidance with a tiny height offset. Imagery-offset: do not snap buildings to road edges. Footprints under 4 m2 are dropped (4). `building:part` and multipolygon relations: not present in this box, must be supported before the full district. Setback: road width is carriageway only, so a building footprint can overlap the sidewalk strip; clip sidewalk to the footprint edge.

**Dhaka-specific.** Density 3,152 buildings/km2, 45% footprint cover in this box, very little set-back, narrow lanes and alleys (lane widths default 2.5-2.8 m for residential/living streets), mixed informal structures (321 small footprints flagged `informal`: tin sheds, shops, kiosks, which should map to a separate low-poly kit, not 1-level concrete boxes), overhead cables, rooftop clutter, and an elevated Metro viaduct over the main road. These need an authored "kit" layer and decals rather than geometry from OSM alone; OSM footprints give the layout but not the streetscape. Informal street furniture (vendors, rickshaw stands) is not in OSM at all and should come from a hand-authored overlay layer keyed to road edges (the prototype already carries `lit`, `sidewalk`, `bus_stop`, `street_lamp`).

## 7. Streaming plan (Godot 4.7.x)

The engine is **Godot 4.7.x**, Owner-approved **pending S-0** (ADR-001 at commit `57b2845`). There is no in-box open-world streamer comparable to UE World Partition; we build one on the WorldTile / road-graph contracts (risk R3 in `ARCHITECTURE.md`). This section is design, not a measured Godot run.

### 7.1 Source tiles, baked tiles, and ids

- Grid: **256 m** square tiles, `ix = floor(x/size)`, `iy = floor(y/size)`, id = `f"{ix:+d}_{iy:+d}"` (example `+0_+0`). Chosen from measured density: a 256 m tile in this box holds at most 275 buildings and 48 road edges (~160 KB GeoJSON). 128 m and 512 m remain generable (manifest parameter) but 256 m is the contract size (Proposed in INTEGRATION_GUIDELINES §3.2; confirmed in the Architect's answers).
- **Source tiles** (this pipeline): `out/tiles_256/` + `out/road_graph/`, gitignored, **soft cap 2 MB** per source tile. **No clipping at source**; edges in a road-graph chunk are never clipped.
- **Baked tiles:** `data/tiles/`. Geometry stored in **tile-local float32** with a **float64 tile origin**. Only tiny fixtures are committed.
- **8 MB cap** (INTEGRATION_GUIDELINES §7, Proposed): applies to the **baked/exported per-tile bundle** (all files for that tile), not to the gitignored source JSON. Measured source sizes on 2026-12-04: largest GeoJSON tile 159,217 bytes; largest road-graph chunk 415,879 bytes; largest same-id pair 575,096 bytes — all under both the 2 MB source soft cap and the 8 MB baked cap, but the baked bundle has not been produced, so the 8 MB cap is **unverified** for cooked output.

### 7.2 Halo vs streamer ring (both)

- The **48 m halo** is a **data property of road-graph chunks**: a chunk file contains every directed edge that intersects the chunk box buffered by 48 m (whole edges, never clipped, stable ids reused across chunks), plus junctions whose polygons intersect that box. This is part of `dow-road-graph/1.1`.
- The **streamer ring** is a **load policy**: keep 1 tile dense and 2 tiles low-detail around the player (tune at S-0). It is not a substitute for the halo; traffic at a tile border still sees complete approach geometry from the halo records.

### 7.3 Godot importer and streamer (to be built after S-0 pins the patch)

- `game/modules/world` (typed GDScript): import a baked tile into a scene — grey-box / kit `MultiMeshInstance3D` for buildings, spline or ribbon meshes for roads, props as instances. No game rules in scenes (ADR-005). Scenes are text `.tscn` or generated by `tools/`.
- `extensions/world` (GDExtension, C++, `godot-cpp`): tile streamer (load/unload a 256 m tile, ring policy, budget hooks). Hot path, as listed in ADR-001. **No C#.**
- `libs/dow_tile` / `libs/dow_roadgraph`: engine-free C++20, no engine headers (ADR-002). `IWorldQuery` (`ground_z`, `tile_for`, `is_tile_loaded`, `nearest_road_edge`, …) lives here: thread-safe reads, `Unknown` for unloaded tiles, never blocks. Skeletons wait for S-0.
- Coordinates: files stay in the contract frame; only `DowCoord` converts to Godot axes. Double-precision Godot builds are **not** used (ADR-007's engine-side rule, and unnecessary given tile-local float32 at bake).
- Traffic and NPC navigation read `dow-road-graph/1.1` and `IWorldQuery`, not render meshes (ARCHITECTURE.md dependency graph).
- Pedestrian navmesh can still use the source no-clip / `overlaps_tiles` rule at bake time, then be stored per baked tile.
- S-0 gate that this pipeline must enable (ADR-001 criterion 4): *“Tile streaming: load/unload a 256 m tile (from the WorldTile contract) with no frame > 50 ms.”* INTEGRATION_GUIDELINES also budgets ≤ 3 ms/frame amortised. **Unmeasured** until an importer exists.
- Portable-by-construction (ADR-010): no platform-specific APIs outside `libs/dow_core/platform/`; forward slashes and `res://` / `user://` only; no case-colliding filenames.

### 7.4 Rejected alternative: UE5 World Partition and PCG

An earlier revision of this document treated UE5 World Partition (128 m cells, centimetres, Data Layers, HLOD) and PCG as the primary mapping, with Godot as a short fallback. **That mapping is rejected as the plan.**

ADR-001 (Accepted-by-Owner, pending S-0): Godot 4.x is the runtime/editor; *“UE5 is conditional only (rev 3).”* The Owner has an 8 GB MacBook Air M2 and no second PC; Epic's macOS minimum is 16 GB RAM, so UE5 is not viable now. UE5 would be re-opened only if the Owner later has a Mac with ≥ 16 GB (or a second capable PC) *and* wants UE-class fidelity.

If that ever happens, the same 256 m source tiles remain the unit and only the importer changes. World Partition, PCG, UE centimetres, and Large World Coordinates are then a possible adapter, not a reason to change the GIS pipeline. They are not to be designed against in current work.

Unity or a custom engine are likewise not in the plan; the same remark applies (tiles stay the unit).

## 8. Performance risks and mitigations

| Risk | Evidence / reasoning | Mitigation |
| --- | --- | --- |
| Very dense buildings, draw calls | 3,152 buildings/km2, up to 275 per 256 m tile; about 84k in the four-area box (Geo Researcher count) | Instanced facade modules, atlas materials, merged far LODs, a low-detail tile in the streamer ring, cap draw distance of small buildings, flag `informal` shapes for a cheap kit |
| Triangle/vertex budget | about 11 tris/building for plain boxes (measured vertex mean 4.4); facades multiply it | LOD0 only near player; impostor LODs beyond ~120 m (budget in INTEGRATION_GUIDELINES §7); strip hidden faces on shared walls |
| Navmesh / traffic graph size | the box has 356 edges; the four-area district has about 4.8k highway ways *(Geo Researcher count)* so roughly 10k+ edges | Tile-based navmesh with streaming; traffic graph is `dow-road-graph/1.1` chunks (48 m halo), simulated only near the player |
| Memory | whole-district raw tile data is small (about 9 MB Parquet *estimate*), runtime meshes are the cost | Stream by tile; unload beyond the ring; share meshes/materials; game-process budget ≤ 3 GB on the 8 GB M2 Air |
| Build / import time | prototype pipeline is 1.3 s; import time in Godot is unmeasured | Incremental per-tile bake keyed by a content hash of the tile; parallel tile workers |
| Floating-point / large world | Prototype road-graph coordinates stay inside about 530 m of the origin; unclipped MRT Line 6 ways in source tiles reach about ±4 km | Bake stores tile-local float32 + float64 tile origin, so the 8,192 m single-precision caution does not apply to stored data. Never put UTM-sized (un-origin-subtracted) values in float32. |
| Missing height data | 98% of buildings defaulted | Provenance flag, override table, avoid over-claiming accuracy in credits and docs |
| Source data drift | live OSM edits; stale mirrors observed | Pin snapshot timestamp in manifest; fetch retry/validate; periodic diff in CI |
| Elevation errors | DSM not ground | Do not use 30 m DSM for road grade; hand-authored profiles |
| Roundabout / flyover geometry | multi-level structures only partly mapped | Special-case them as authored assets |
| Fetch reliability | Overpass 502s and broken mirrors seen | Cache raw, retry with backoff, validate JSON, prefer a pinned extract (e.g. Geofabrik/BBBike) for repeatable CI; eventually consume `data/geo` |

No frame-time, memory or draw-call figure is claimed: there is no Godot build to measure. Proposed budgets are in `INTEGRATION_GUIDELINES.md` §7 (30 fps / 33.3 ms heat-soaked on the M2 Air at 1280×720 internal; tile streaming ≤ 3 ms/frame amortised and no frame > 50 ms on tile load; ≤ 8 MB baked per 256 m tile).

## 9. Licensing, provenance, and repo layout

- OpenStreetMap data is ODbL 1.0. Required attribution text: **"Contains data from OpenStreetMap contributors, ODbL"** (credits screen, tile manifest field `source.attribution`, Parquet metadata `dow:license`, and the preview image all carry it). Share-alike applies to a *derived database* if it is publicly used: the processed tiles/graph are such a database, so the derived tile data (not the game as a whole, in the usual reading; **not legal advice**) must be offered under ODbL if distributed; the design keeps it as a separable data package. Original game code and art are not affected by the share-alike term under the usual interpretation of "produced works".
- **Status:** ODbL acceptance and the real brands/landmarks policy are Owner decisions (ADR-009, Accepted-by-Owner). The Geo Researcher's boundary/extent confirmation for the four-area district and the `ASSET_SOURCES_AND_LICENSES.md` rows for (a) OSM Overpass extract and (b) Copernicus GLO-30 (the DEM licence terms were **not read** by me) are still needed before any derived data beyond tiny fixtures is committed.
- Generated artifacts (raw JSON, DEM, full source tiles, Parquet, previews, baked tiles) stay out of git (ADR-004: no-LFS default, generated artifacts never committed, hard LFS cap ≤ 2 GiB). They are produced into `out/` (gitignored) or `data/tiles/` (generated, git-ignored except fixtures). Only code, docs, overlays, and the tiny fixture under `data/fixtures/worldgen/` are committed.
- **Owned paths** (Architect, `docs/architecture/module-boundaries.md` + 2026-12-04 answers): `libs/dow_roadgraph/**`, `libs/dow_tile/**`, `game/modules/world/**`, `extensions/world/**`, `tools/worldgen/**`, `data/tiles/**` (generated, git-ignored), and now **`docs/worldgen/**`**. PRs go into `develop` only (ADR-009). Cross-boundary edits and `data/schemas/**` also need Architect review.

## 10. Open questions

**Settled on 2026-12-04 (Architect answers; pending their follow-up docs SHA):** engine = Godot 4.7.x pending S-0 (ADR-001); contract = `dow-road-graph/1.1` (v0 superseded); CRS = EPSG:32646 minus integer origin, not true ENU; 48 m halo and streamer ring both stand; 8 MB cap is for the baked bundle, 2 MB soft cap for source tiles in `out/`; no source clipping; bake uses tile-local float32 + float64 origin; docs live in `docs/worldgen/`; tile ids use `+0_+0`; fixtures in `data/fixtures/worldgen/`; no C#; C++ skeletons wait for S-0. Treat these as the planning baseline.

Still open:

1. Opening-district boundary and extents from the Geo Researcher; the prototype used a 0.54 km² test box only. (Geo G1–G3 were not in architecture commit `57b2845`.)
2. Building height strategy: accept defaults for the prototype, or fund a source (imagery estimates, field survey, community tagging).
3. Elevation: flat plus authored structures vs a bare-earth DTM, and the DEM licence (still unread).
4. Multipolygon / `building:part` support and hole handling are not implemented yet.
5. Dual carriageway/median and intersection-mesh algorithms are designed here but not implemented even in prototype form.
6. Official JSON Schema files under `data/schemas/` were not in commit `57b2845`; the Architect is writing `dow-road-graph.1.1.schema.json` and a source-tile schema. The fixture in `data/fixtures/worldgen/` is meant for that validation once the SHA lands.
7. When `data/geo` is available, move fetch out of `tools/worldgen` (or keep it only as a dev fallback).
