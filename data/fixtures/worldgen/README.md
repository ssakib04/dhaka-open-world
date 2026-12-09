# data/fixtures/worldgen

Tiny **real** fixture cut from the Mirpur 10 core prototype outputs in `out/`, for schema and contract tests. It is not invented data.

**Contains data from OpenStreetMap contributors, ODbL 1.0.**

The Chief Architect asked for a road-graph + source-tile fixture totalling ≤ 200 KB under this directory, to validate against `data/schemas/` once those files land. Files here are verbatim copies (or a field excerpt of the manifest) — records were not rewritten.

## Files and sizes

Sizes are exact byte counts of the files in this directory after they were copied (also listed at the end of this README when measured). Budget: **≤ 200 KiB (204,800 bytes) for the whole directory, including this README.**

| File | What it is |
| --- | --- |
| `tile_+0_-2.geojson` | Source tile `+0_-2`, copied verbatim from `out/tiles_256/tile_+0_-2.geojson` (pipeline run 2026-12-04 01:29 Asia/Dhaka). |
| `chunk_+0_-2.json` | Road-graph chunk `+0_-2`, schema `dow-road-graph/1.1`, copied verbatim from `out/road_graph/chunk_+0_-2.json` (export 2026-12-04 02:03 Asia/Dhaka). |
| `graph_manifest_excerpt.json` | CRS / origin / halo / `drivingSide` fields taken from `out/road_graph/graph_manifest.json`, plus the manifest row for this one chunk. Not the full 17-chunk manifest. |
| `README.md` | This file. |

Why this tile, not a hand-sliced subset of the denser `+0_+0` (which is 575 KB as a pair, over budget): `+0_-2` is a complete real chunk+tile pair, internally the same as the export (including the export's existing dangling `in_edge_ids` / `out_edge_ids` on some halo nodes — those were **not** cleaned up). It is small enough to commit and still has named places, a halo, oneway primaries, roundabout control, a roundabout-entry signal approach, and snapped POIs.

## Contract frame

Local metres = EPSG:32646 minus integer origin `(232043, 2635564)` ≈ lon/lat `(90.37, 23.809)`, axes X east, Y north, Z up, float64. Tile id format `+0_-2`. Bounds of this tile: `[0, -512, 256, -256]` m. Halo 48 m (halo bounds `[-48, -560, 304, -208]`). `drivingSide` is `left`.

## What the source tile contains

- **10 road segments** on unnamed residential ways (OSM ways 377831248, 377831249, 465106288, 465106290, 521883648, 677364350, 677364351).
- **12 intersection points** (6 `junction`, 6 `dead_end`; none flagged `signalized` on the tile layer).
- **57 buildings:** 54 `building=yes`, 2 `commercial`, 1 `house`. `height_src`: 52 `default_area_class`, 3 `default_type`, 2 `osm_levels`. None of the buildings in this tile are named.
- **2 areas:** OSM way 367277324, `leisure=playground` (unnamed); OSM way 367277891, `leisure=park`, name **Senpara Eidgah**.

## What the road-graph chunk contains

- Schema `dow-road-graph/1.1` / `schema_version` `"1.1"`.
- **20 owned** directed edges and **90 halo** edges (110 edge records, 57 nodes). Owned edges in this chunk are all class `local` / `highway=residential`. Named roads appear on **halo** edges, which is the point of the 48 m halo: Water Tank Road, Section-10; 8 no.; Benaroshi Polli Road; Senpara Parbata; Road No. 1; 7 no.; Line 1; Road no. 3; **Mirpur 14 Rd** (`highway=primary`, oneway); a halo edge named **Mirpur-10 Circle**.
- **16** directed edges with `one_way=true`.
- **2 junctions** with `control=roundabout` (`control_src=osm_junction_roundabout`): OSM nodes **3508724253** and **3508724263**. Node 3508724253 has a `signal_approaches` entry for OSM signal **6577899004** (`dist_m` 24.42, `control_preserved` = `roundabout`). This matches the agreed consumer rule: the junction stays `control=roundabout` and the signal stays an edge feature.
- **POIs (5), snapped to edges:**
  - Aria CNG Filling Station (`amenity=fuel`, OSM node 11685386145)
  - Hope Shopping Market (`amenity=marketplace`, OSM node 11955030513)
  - Ariya CNG Filling Station, Gas station (`amenity=fuel`, OSM node 13264848838)
  - two uncontrolled zebra crossings (OSM nodes 6578044253 and 6578044254, `crossing_ref=zebra`)
- **0** restrictions, **0** obstacles, **0** alleys in this chunk.
- Some `in_edge_ids` / `out_edge_ids` on nodes refer to directed edges that are not in this chunk (including some incident edges of the two roundabout nodes). That is how the full export looks today; the fixture does not invent missing edges or drop the dangling ids.

## What this fixture is not

- It is not a baked Godot tile (`data/tiles/`) and is not a WorldTile v0 sketch file.
- It is not the full Mirpur 10 export (17 tiles / 17 chunks).
- It has not yet been validated against `data/schemas/`, because those schema files were not in architecture commit `57b2845`.

## Measured sizes (this copy)

| File | Bytes |
| --- | ---: |
| `README.md` | 4,853 |
| `chunk_+0_-2.json` | 135,082 |
| `graph_manifest_excerpt.json` | 1,184 |
| `tile_+0_-2.geojson` | 35,708 |
| **Total** | **176,827** |
