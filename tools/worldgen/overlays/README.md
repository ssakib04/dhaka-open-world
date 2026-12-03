# tools/worldgen/overlays — hand-authored data for the road-graph export

Nothing in these files comes from OpenStreetMap. They are authored by people, with a stated source, and **must not be filled with guessed numbers**. The real files shipped here are empty on purpose.

| File | Role |
|---|---|
| `obstacle_overlay.json` | Real overlay read by `road_graph_export.py` (`--overlay` to override). Empty: `{"version":1,"obstacles":[]}`. |
| `obstacle_overlay.example.json` | Format example. Entries flagged `"illustrative_only": true` are ignored by the exporter; their coordinates are placeholders. |
| `obstacle_overlay.schema.json` | JSON Schema (draft-07). The exporter validates with a small built-in checker (no extra dependency) that enforces the same required fields. |
| `edge_overrides.json` | Real per-edge width overrides (`--edge-overrides`). Empty. |
| `alley_edges.json` | Real alley list read by `--alley-edges`. Empty: `{"version":1,"edges":[]}`. |
| `alley_edges.example.json` / `alley_edges.schema.json` | Format example (illustrative_only) and JSON Schema. |

## Obstacle overlay (MRT-6 viaduct decks, piers, other overhead structures)

Each obstacle: `id` (string), `kind` (`viaduct_deck` \| `pier` \| `overhead_structure` \| `other`), `polygon` (>= 3 points, ring not closed), `polygon_crs` (`local` = metres east/north of the manifest `origin_xy`, or `EPSG:4326` = `[lon, lat]`), `blocks_vehicles` (bool; piers true, decks false), `clearance_m` (vertical clearance above the road surface under the structure, number or `null` = unknown), `source` (who/what the numbers come from), optional `source_note`, `verified` (bool).

Export behaviour: every chunk whose halo box (chunk +48 m) intersects an obstacle polygon carries a copy under `obstacles`. If an obstacle has a numeric `clearance_m`, the exporter **overrides** `clearance_m` on every intersecting edge (`clearance_src: "obstacle_overlay"`, `clearance_verified` from the overlay `verified` flag). OSM `maxheight` remains the source when no overlay clearance applies; values outside 3–8 m are kept but `clearance_verified` is false so consumers must not use them for blocking. The shipped overlay is empty; no measurement was invented.

## Edge width overrides

`{"version":1,"edges":[{"osm_way_id":123,"dir":null,"widthL_m":3.5,"widthR_m":3.5,"source":"field survey 2027-01-01","verified":true}]}`. `dir` null = both directions, 0/1 = only that direction (OSM node order / against it). Left/right are given relative to the **OSM way direction** and are swapped automatically for `dir` 1. The exporter writes the result into the directed edge's `width_override` (`{widthL,widthR,source,verified}`); `widthL`/`widthR` keep the default values and their `*_src` so the provenance of the default stays visible. Consumers use `width_override` when it is not null.


## Alley list

`{"version":1,"edges":[{"osm_way_id":123,"dir":null,"source":"field survey 2027-01-01","verified":true}]}`. `dir` null = both directed edges of that way, 0/1 = only that direction. This is a positive list: it sets `is_alley=true` and `alley_src="authored"`. It does not clear an alley already set from `service=alley` or a tagged OSM width ≤ 4.5 m. Class-default widths never set the flag by themselves.
