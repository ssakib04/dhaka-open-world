# tools/worldgen

Engine-neutral GIS-to-game pipeline prototype for Dhaka Open World (OSM -> local-metre road graph, building footprints, tiles). Design and results: [`docs/architecture/worldgen-architecture.md`](../../docs/architecture/worldgen-architecture.md). That note is in `docs/architecture/` because the Chief Architect defined that directory for working notes on system boundaries, data flow, and runtime structure. The architect's existing files in that directory were not edited.

Data: Contains data from OpenStreetMap contributors, ODbL. Generated data is **not committed**: everything is written under `<repo>/out/` (gitignored).

## Run

```
python -m venv .venv && .venv/bin/pip install -r tools/worldgen/requirements.txt
.venv/bin/python tools/worldgen/dow_pipeline.py            # uses cached out/cache/raw_overpass.json, fetches if missing
.venv/bin/python tools/worldgen/dow_pipeline.py --refetch  # re-query Overpass (retries across mirrors; can take a minute)
.venv/bin/python tools/worldgen/verify_outputs.py          # read-back checks
```
Road-graph export for the Vehicle/Traffic consumer (agreed v1.1 contract (`schema_version` 1.1): [`docs/architecture/road-graph-export-feasibility.md`](../../docs/architecture/road-graph-export-feasibility.md) section 9):
```
.venv/bin/python tools/worldgen/fetch.py --extended      # extended Overpass query (restrictions, give_way, traffic_calming, extra POIs) -> out/cache/raw_overpass_v2.json
.venv/bin/python tools/worldgen/road_graph_export.py     # -> out/road_graph/ (graph_manifest.json, chunk_<ix>_<iy>.json, restrictions_all.json, ...)
.venv/bin/python tools/worldgen/verify_road_graph.py     # independent checks (ids, halo, junction polygons, schema); exit 1 on failure
```
Hand-authored inputs (obstacle polygons for the MRT viaduct/piers, per-edge width overrides, alley list): `tools/worldgen/overlays/` (empty by design; see its README).

Options: `--tile 256` (metres), `--crs EPSG:32646` (any pyproj CRS string). The test bbox (Mirpur 10 core) is `BBOX` in `dow_pipeline.py` and `fetch.py`.

Outputs: `out/tiles_<size>/tile_<ix>_<iy>.geojson`, `out/parquet/<layer>.parquet`, `out/manifest.json`, `out/stats.json`, `out/preview.png`, `out/verify.json`; caches in `out/cache/` (raw Overpass JSON, Copernicus DEM window, query, fetch log).

Tested with Python 3.13, requests 2.34.2, shapely 2.2.0, pyproj 3.8.0, pyarrow 26.0.1, numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, rasterio 1.5.2 (on the box, 2026-12-04). Not tested on other versions or Windows.

Known gaps: no multipolygon/`building:part` assembly, no holes, no intersection meshes, no engine importer, DEM is a 30 m DSM (not usable for road grade). All defaults (lanes, widths, speeds, floor heights) are assumptions, flagged by `*_src` fields.
