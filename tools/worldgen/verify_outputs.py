"""Independent read-back checks of the written outputs (does not reuse pipeline objects)."""
import json, glob, pathlib, collections
import pyarrow.parquet as pq, shapely
from shapely.geometry import shape
root = pathlib.Path(__file__).resolve().parents[2]/"out"
man = json.loads((root/"manifest.json").read_text()); res = {}
cnt = collections.Counter(); bad = 0; outside = 0
for f in glob.glob(str(root/"tiles_256/*.geojson")):
    fc = json.load(open(f)); b = fc["tile"]["bounds"]
    for ft in fc["features"]:
        cnt[ft["properties"]["layer"]] += 1
        g = shape(ft["geometry"])
        if not g.is_valid: bad += 1
        if ft["properties"]["layer"] == "building":
            c = g.centroid
            if not (b[0] <= c.x < b[2] and b[1] <= c.y < b[3]): outside += 1
res["geojson_feature_counts"] = dict(cnt); res["invalid_geoms_in_tiles"] = bad; res["buildings_centroid_outside_owner_tile"] = outside
res["manifest_tile_count"] = len(man["tiles"]); res["tile_files_found"] = len(glob.glob(str(root/"tiles_256/*.geojson")))
res["manifest_counts"] = man["counts"]
pqc = {}
for f in sorted(glob.glob(str(root/"parquet/*.parquet"))):
    t = pq.read_table(f); pqc[pathlib.Path(f).stem] = t.num_rows
    if "wkb" in t.column_names:
        g = shapely.from_wkb(t.column("wkb").to_numpy(zero_copy_only=False)); assert all(x is not None for x in g)
res["parquet_rows"] = pqc
res["parquet_matches_geojson"] = (pqc["buildings"] == cnt["building"] and pqc["roads"] == cnt["road"])
print(json.dumps(res, indent=1)); (root/"verify.json").write_text(json.dumps(res, indent=1))
