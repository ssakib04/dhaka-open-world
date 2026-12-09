# tools/worldgen

Python GIS-to-game pipeline prototype for Dhaka Open World (OSM -> local-metre road graph, building footprints, 256 m source tiles).

Design and results: [`docs/worldgen/worldgen-architecture.md`](../../docs/worldgen/worldgen-architecture.md).

Road-graph contract (`dow-road-graph/1.1`, agreed with the Vehicle/Traffic Engineer and confirmed by the Chief Architect, 2026-12-04): [`docs/worldgen/road-graph-export-feasibility.md`](../../docs/worldgen/road-graph-export-feasibility.md) section 9.

A tiny real fixture (tile + chunk `+0_-2`, ≤ 200 KB) for schema validation: [`data/fixtures/worldgen/`](../../data/fixtures/worldgen/).

Engine (planning baseline): **Godot 4.7.x**, Owner-approved **pending spike S-0** (ADR-001). The runtime (not in this folder) is C++20 engine-free libs + GDExtension (`godot-cpp`) with GDScript glue. **No C#.** C++ skeletons are held until S-0 pins the engine. Source tiles and road-graph JSON in this tool are engine-neutral.

Contract frame: local metres = EPSG:32646 minus an integer origin from the world manifest, X east, Y north, Z up, float64.

Data: Contains data from OpenStreetMap contributors, ODbL. Generated data is **not committed**: full outputs are written under `<repo>/out/` (gitignored; soft cap 2 MB per source tile). Baked tiles will go to `data/tiles/` (also gitignored except fixtures).

## Run

```
python -m venv .venv && .venv/bin/pip install -r tools/worldgen/requirements.txt
.venv/bin/python tools/worldgen/dow_pipeline.py            # uses cached out/cache/raw_overpass.json, fetches if missing
.venv/bin/python tools/worldgen/dow_pipeline.py --refetch  # re-query Overpass (retries across mirrors; can take a minute)
.venv/bin/python tools/worldgen/verify_outputs.py          # read-back checks
```

Road-graph export for the Vehicle/Traffic consumer:

```
.venv/bin/python tools/worldgen/fetch.py --extended      # extended Overpass query (restrictions, give_way, traffic_calming, extra POIs) -> out/cache/raw_overpass_v2.json
.venv/bin/python tools/worldgen/road_graph_export.py     # -> out/road_graph/ (graph_manifest.json, chunk_<ix>_<iy>.json, restrictions_all.json, ...)
.venv/bin/python tools/worldgen/verify_road_graph.py     # independent checks (ids, halo, junction polygons, schema); exit 1 on failure
```

Hand-authored inputs (obstacle polygons for the MRT viaduct/piers, per-edge width overrides, alley list): `tools/worldgen/overlays/` (empty by design; see its README).

Options: `--tile 256` (metres), `--crs EPSG:32646` (any pyproj CRS string; the contract frame is EPSG:32646 minus the integer origin). The test bbox (Mirpur 10 core) is `BBOX` in `dow_pipeline.py` and `fetch.py`.

Outputs: `out/tiles_<size>/tile_<ix>_<iy>.geojson` (ids like `+0_+0`), `out/parquet/<layer>.parquet`, `out/manifest.json`, `out/stats.json`, `out/preview.png`, `out/verify.json`; caches in `out/cache/` (raw Overpass JSON, Copernicus DEM window, query, fetch log).

Tested with Python 3.13, requests 2.34.2, shapely 2.2.0, pyproj 3.8.0, pyarrow 26.0.1, numpy 2.5.5, scipy 1.18.1, matplotlib 3.11.2, rasterio 1.5.2 (on the box, 2026-12-04). Not tested on other versions or Windows.

Known gaps: no multipolygon/`building:part` assembly, no holes, no intersection meshes, no Godot importer yet (held until S-0), DEM is a 30 m DSM (not usable for road grade). All defaults (lanes, widths, speeds, floor heights) are assumptions, flagged by `*_src` fields.

## CI

`.github/workflows/worldgen.yml` runs the Mirpur 10 core pipeline on a free `ubuntu-latest` runner (Python 3.12). It runs on manual dispatch, and on push or pull request when `tools/worldgen/**` or the workflow file changes. The job installs `requirements.txt` (pip cache), restores or saves `out/cache` with a key from `fetch.py`, then runs:

```
python tools/worldgen/fetch.py --extended
python tools/worldgen/dow_pipeline.py
python tools/worldgen/verify_outputs.py
python tools/worldgen/road_graph_export.py
python tools/worldgen/verify_road_graph.py
```

If every Overpass mirror fails, the job fails. `out/tiles_256` and `out/road_graph` are uploaded as the artifact `worldgen-mirpur10` and kept for 14 days. Those outputs are not committed.
