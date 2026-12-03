"""
Dhaka Open World - GIS-to-game pipeline prototype (engine-neutral).
Stages: fetch -> clean -> project -> graph -> buildings -> tile/write.
Run:  python tools/worldgen/dow_pipeline.py [--tile 256] [--crs EPSG:32646] [--refetch]
All outputs under <repo>/out (gitignored); raw cache under out/cache/.
"""
import argparse, collections, hashlib, json, math, os, pathlib, re, sys, time
import numpy as np
import shapely
from shapely.geometry import LineString, Point, Polygon, mapping, box
from shapely.geometry.polygon import orient
from shapely.validation import make_valid
from shapely.strtree import STRtree
from pyproj import Transformer, Geod

ROOT = pathlib.Path(__file__).resolve().parents[2]   # repo root (tools/worldgen/<this file>); generated data goes to ROOT/out (gitignored)
CACHE = ROOT/"out/cache"
BBOX = (23.806, 90.366, 23.812, 90.374)   # S,W,N,E  (lat/lon)  Mirpur-10 core, ~0.67 km x ~0.82 km
RAW = CACHE/"raw_overpass.json"
# Bangladesh TM (BTM) parameters on the WGS84 ellipsoid (no Gulshan-303 datum shift); NOTE: EPSG:7767 is *Maharashtra*, not BTM.
BTM_WGS84 = "+proj=tmerc +lat_0=0 +lon_0=90 +k=0.9996 +x_0=500000 +y_0=-2000000 +datum=WGS84 +units=m +no_defs"
DEM_TIF = CACHE/"dem_cop30_window.tif"
DEM_URL = ("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_N23_00_E090_00_DEM/"
           "Copernicus_DSM_COG_10_N23_00_E090_00_DEM.tif")
T = {}  # stage timings
def timed(name):
    class _C:
        def __enter__(s): s.t=time.time()
        def __exit__(s,*a): T[name]=round(time.time()-s.t,3)
    return _C()

# ----------------------------------------------------------------------------- defaults (ASSUMPTIONS - see docs)
VEHICLE = {"motorway","motorway_link","trunk","trunk_link","primary","primary_link","secondary","secondary_link",
           "tertiary","tertiary_link","unclassified","residential","living_street","service","road"}
PED = {"footway","pedestrian","steps","path","cycleway","track","corridor","bridleway"}
SKIP_HW = {"proposed","construction","raceway","abandoned","platform","bus_stop","street_lamp","crossing","traffic_signals","stop","elevator"}
# class: (lanes_two_way, lanes_one_way, lane_width_m, maxspeed_kmh, sidewalk_default_width_m)
ROAD_DEF = {
 "motorway":(4,2,3.5,80,0),"trunk":(4,2,3.5,60,0),"primary":(4,2,3.3,40,2.0),"secondary":(2,2,3.2,40,2.0),
 "tertiary":(2,1,3.0,30,1.5),"unclassified":(2,1,3.0,30,1.0),"residential":(2,1,2.8,20,1.0),
 "living_street":(2,1,2.5,15,0.5),"service":(1,1,2.5,15,0.0),"road":(2,1,3.0,20,0.0)}
PED_W = {"footway":1.5,"pedestrian":3.0,"steps":1.5,"path":1.2,"cycleway":2.0,"track":2.5,"corridor":2.0,"bridleway":2.0}
LEVEL_H = {"residential":3.0,"house":3.0,"apartments":3.0,"yes":3.0,"commercial":3.5,"retail":3.5,"office":3.5,"school":3.6,
           "college":3.6,"university":3.6,"hospital":4.0,"mosque":4.5,"industrial":4.5,"shed":3.0,"train_station":5.0}
LEVEL_DEFAULT = {"apartments":6,"commercial":5,"retail":3,"office":6,"school":3,"college":4,"university":4,"hospital":5,
                 "mosque":2,"industrial":1,"shed":1,"garage":1,"garages":1,"hut":1,"roof":1,"train_station":2,"residential":5,"house":4}
FLOOR_FALLBACK = 3.0

def num(s):
    if s is None: return None
    m = re.match(r"^\s*(-?\d+(?:[.,]\d+)?)\s*(m|ft|'|feet)?", str(s))
    if not m: return None
    v = float(m.group(1).replace(",", "."))
    if m.group(2) in ("ft","'","feet"): v *= 0.3048
    return v
def inum(s):
    v = num(s); return None if v is None else int(round(v))
def hseed(i, n):  # deterministic pseudo-random in [0,n)
    return int(hashlib.md5(str(i).encode()).hexdigest(), 16) % n

# ----------------------------------------------------------------------------- stage 1: fetch (see fetch.py)
def fetch_dem(bbox, force=False):
    if DEM_TIF.exists() and not force: return True
    try:
        import rasterio
        from rasterio.windows import from_bounds
        s,w,n,e = bbox; pad = 0.004
        with rasterio.open(DEM_URL) as ds:
            win = from_bounds(w-pad, s-pad, e+pad, n+pad, ds.transform).round_offsets().round_lengths()
            a = ds.read(1, window=win); tr = ds.window_transform(win)
            prof = dict(driver="GTiff", height=a.shape[0], width=a.shape[1], count=1, dtype="float32", crs=ds.crs, transform=tr)
        with rasterio.open(DEM_TIF, "w", **prof) as o: o.write(a, 1)
        return True
    except Exception as ex:
        print("DEM fetch failed:", repr(ex)[:200]); return False

# ----------------------------------------------------------------------------- stage 2: load + project
def load(raw=RAW):
    d = json.loads(pathlib.Path(raw).read_text())
    nodes, ways, rels = {}, {}, {}
    for e in d["elements"]:
        if e["type"]=="node":
            # Overpass 'out body; >; out skel' emits tagged nodes twice (2nd copy has no tags): keep the tagged one
            if e["id"] not in nodes or e.get("tags"): nodes[e["id"]] = e
        elif e["type"]=="way": ways[e["id"]] = e
        else: rels[e["id"]] = e
    return d, nodes, ways, rels

CLIP_MARGIN = 50.0   # metres beyond the bbox kept (so the boundary tiles have context); everything farther is dropped
class Proj:
    def __init__(self, crs, bbox, margin=CLIP_MARGIN):
        s,w,n,e = bbox
        self.crs = crs
        self.fwd = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
        cx, cy = self.fwd.transform((w+e)/2, (s+n)/2)
        self.origin = (round(cx), round(cy))     # integer metres so offset is exactly representable in JSON/float32
        self.origin_lonlat = ((w+e)/2, (s+n)/2)
        x0, y0 = self.fwd.transform(w, s); x1, y1 = self.fwd.transform(e, n)
        self.clip = (x0-self.origin[0]-margin, y0-self.origin[1]-margin, x1-self.origin[0]+margin, y1-self.origin[1]+margin)
    def inside(self, x, y): return self.clip[0] <= x <= self.clip[2] and self.clip[1] <= y <= self.clip[3]
    def ll(self, lon, lat):
        x, y = self.fwd.transform(lon, lat); return x-self.origin[0], y-self.origin[1]
    def ll_many(self, lons, lats):
        x, y = self.fwd.transform(np.asarray(lons), np.asarray(lats))
        return x-self.origin[0], y-self.origin[1]

def crs_comparison(bbox):
    """Scale distortion of candidate CRSs over the bbox vs WGS84 geodesic (east-west and north-south baselines)."""
    s,w,n,e = bbox; g = Geod(ellps="WGS84"); out = {}
    mlat = (s+n)/2
    for crs in ("EPSG:32646","EPSG:9678",BTM_WGS84):
        try:
            t = Transformer.from_crs("EPSG:4326", crs, always_xy=True)
            x0,y0 = t.transform(w,mlat); x1,y1 = t.transform(e,mlat)
            d_ew = math.hypot(x1-x0,y1-y0); g_ew = g.inv(w,mlat,e,mlat)[2]
            x0,y0 = t.transform((w+e)/2,s); x1,y1 = t.transform((w+e)/2,n)
            d_ns = math.hypot(x1-x0,y1-y0); g_ns = g.inv((w+e)/2,s,(w+e)/2,n)[2]
            out[str(crs)[:60]] = dict(ew_scale=d_ew/g_ew, ns_scale=d_ns/g_ns, ew_error_per_km_m=(d_ew/g_ew-1)*1000)
        except Exception as ex:
            out[str(crs)[:60]] = dict(error=repr(ex)[:120])
    return out

# ----------------------------------------------------------------------------- stage 3: clean
def parse_oneway(t, hw):
    ow = t.get("oneway"); j = t.get("junction")
    if ow in ("yes","true","1"): return "forward"
    if ow == "-1": return "reverse"
    if ow in ("no","false","0"): return "no"
    if j in ("roundabout","circular") or hw in ("motorway","motorway_link"): return "forward"
    return "no"

def clip_runs(xs, ys, clip):
    """index ranges [a,b) of nodes inside the clip box, each extended by one node on both sides (keeps edges crossing the boundary)."""
    ins = (np.asarray(xs) >= clip[0]) & (np.asarray(xs) <= clip[2]) & (np.asarray(ys) >= clip[1]) & (np.asarray(ys) <= clip[3])
    runs, i, n = [], 0, len(ins)
    while i < n:
        if ins[i]:
            j = i
            while j+1 < n and ins[j+1]: j += 1
            runs.append((max(0, i-1), min(n, j+2))); i = j+1
        else: i += 1
    return runs

def clean_roads(ways, nodes, proj, stats):
    roads, drop = [], collections.Counter()
    for w in ways.values():
        t = w.get("tags", {}); hw = t.get("highway")
        if not hw: continue
        if hw in SKIP_HW: drop[f"skip_class:{hw}"] += 1; continue
        if t.get("area") == "yes": drop["highway_area(pedestrian plaza)"] += 1; continue
        pts = [nodes[n] for n in w["nodes"] if n in nodes]
        ids = [n for n in w["nodes"] if n in nodes]
        if len(pts) < len(w["nodes"]): drop["missing_nodes"] += 1
        # remove consecutive duplicate node refs
        keep = [0] + [i for i in range(1, len(ids)) if ids[i] != ids[i-1]]
        ids = [ids[i] for i in keep]; pts = [pts[i] for i in keep]
        if len(ids) < 2: drop["degenerate"] += 1; continue
        xs, ys = proj.ll_many([p["lon"] for p in pts], [p["lat"] for p in pts])
        ow = parse_oneway(t, hw)
        if ow == "reverse": ids, xs, ys = ids[::-1], xs[::-1], ys[::-1]
        oneway = ow != "no"
        runs = clip_runs(xs, ys, proj.clip)
        if not runs: drop["outside_clip"] += 1; continue
        if len(runs) > 1 or runs[0] != (0, len(ids)): drop["way_trimmed_to_clip"] += 1
        for (a_, b_) in runs:
          if b_-a_ < 2: continue
          ids_r, xs_r, ys_r = ids[a_:b_], np.asarray(xs)[a_:b_], np.asarray(ys)[a_:b_]
          roads.extend(_mk_road(w, t, hw, ids_r, xs_r, ys_r, oneway, ow))
    stats["roads_dropped"] = dict(drop)
    return roads

def _mk_road(w, t, hw, ids, xs, ys, oneway, ow):
    roads = []
    if True:
        mode = "vehicle" if hw in VEHICLE else "ped"
        base = hw.replace("_link", "") if hw.endswith("_link") else hw
        rec = dict(way_id=w["id"], hw=hw, mode=mode, node_ids=ids, xs=np.asarray(xs), ys=np.asarray(ys), oneway=oneway,
                   name=t.get("name:en") or t.get("name"), name_bn=t.get("name:bn"),
                   surface=t.get("surface"), lit=t.get("lit"), sidewalk=t.get("sidewalk"),
                   layer=inum(t.get("layer")) or 0, bridge=t.get("bridge") not in (None,"no"),
                   tunnel=t.get("tunnel") not in (None,"no"), roundabout=t.get("junction") in ("roundabout","circular"),
                   incline=t.get("incline"), tags_present=sorted(k for k in ("lanes","width","maxspeed","oneway","sidewalk","surface","lit","name") if k in t))
        if mode == "vehicle":
            d = ROAD_DEF.get(base, ROAD_DEF["unclassified"])
            lanes = inum(t.get("lanes")); rec["lanes_src"] = "osm" if lanes else "default"
            rec["lanes"] = lanes if lanes else (d[1] if oneway else d[0])
            rec["lane_width"] = d[2]
            wv = num(t.get("width")); rec["width_src"] = "osm" if wv else "default"
            rec["width"] = wv if wv else round(rec["lanes"]*d[2], 2)
            ms = num(t.get("maxspeed")); rec["maxspeed_src"] = "osm" if ms else "default"
            rec["maxspeed"] = ms if ms else d[3]
            sw = t.get("sidewalk")
            nsw = {"both":2,"left":1,"right":1,"yes":2,"separate":0,"no":0,"none":0}.get(sw)
            rec["sidewalk_width"] = (nsw*d[4]) if nsw is not None else 0.0
            rec["sidewalk_src"] = "osm" if nsw is not None else "unknown"
        else:
            rec.update(lanes=0, lane_width=0, width=num(t.get("width")) or PED_W.get(hw, 1.5), width_src="osm" if t.get("width") else "default",
                       maxspeed=0, sidewalk_width=0.0, lanes_src="n/a", maxspeed_src="n/a", sidewalk_src="n/a")
        roads.append(rec)
    return roads

def way_polygon(w, nodes, proj):
    ids = w["nodes"]
    if len(ids) < 4 or ids[0] != ids[-1] or any(n not in nodes for n in ids): return None, "open_or_missing_nodes"
    xs, ys = proj.ll_many([nodes[n]["lon"] for n in ids], [nodes[n]["lat"] for n in ids])
    p = Polygon(list(zip(xs, ys)))
    if not p.is_valid: p = make_valid(p)
    if p.geom_type == "MultiPolygon": p = max(p.geoms, key=lambda g: g.area)
    elif p.geom_type != "Polygon":
        polys = [g for g in getattr(p, "geoms", []) if g.geom_type == "Polygon"]
        if not polys: return None, "invalid"
        p = max(polys, key=lambda g: g.area)
    if p.is_empty or p.area < 4.0: return None, "area<4m2"
    return orient(p, 1.0), None

def clean_buildings(ways, nodes, proj, stats):
    out, drop = [], collections.Counter()
    for w in ways.values():
        t = w.get("tags", {})
        is_part = "building:part" in t
        if "building" not in t and not is_part: continue
        if t.get("building") == "no": continue
        poly, why = way_polygon(w, nodes, proj)
        if poly is None: drop[why] += 1; continue
        if not proj.inside(poly.centroid.x, poly.centroid.y): drop["outside_clip"] += 1; continue
        btype = t.get("building") if not is_part else "part"
        if btype == "part": btype = t.get("building:part", "yes")
        area = poly.area
        h_tag, lv_tag = num(t.get("height")), inum(t.get("building:levels"))
        min_h = num(t.get("min_height")) or (inum(t.get("building:min_level")) or 0)*3.0
        roof_lv = inum(t.get("roof:levels")) or 0
        fh = LEVEL_H.get(btype, FLOOR_FALLBACK)
        informal = False
        if h_tag:
            height, src, levels = h_tag, "osm_height", lv_tag or max(1, round(h_tag/fh))
        elif lv_tag:
            height, src, levels = lv_tag*fh + (roof_lv*1.5), "osm_levels", lv_tag
        else:
            lv = LEVEL_DEFAULT.get(btype)
            if lv is None:                          # building=yes/other: use footprint area class (ASSUMPTION)
                if area < 40: lv = 1; informal = True
                elif area < 150: lv = 3 + hseed(w["id"], 3)       # 3..5
                else: lv = 4 + hseed(w["id"], 4)                  # 4..7
                src = "default_area_class"
            else:
                if btype in ("house","residential") and area < 40: lv, informal = 1, True
                src = "default_type"
            levels, height = lv, lv*fh
        out.append(dict(id=w["id"], btype=btype, part=is_part, poly=poly, area=round(area,2), levels=int(levels), height=round(float(height),2),
                        min_height=round(float(min_h),2), height_src=src, informal=informal, name=t.get("name:en") or t.get("name"),
                        amenity=t.get("amenity"), roof_shape=t.get("roof:shape"), material=t.get("building:material"),
                        has_addr=any(k.startswith("addr:") for k in t)))
    stats["buildings_dropped"] = dict(drop)
    return out

def clean_misc(ways, nodes, proj):
    areas, lines, barriers_n, points = [], [], [], []
    for w in ways.values():
        t = w.get("tags", {})
        if "highway" in t or "building" in t or "building:part" in t: continue
        kind = next((k for k in ("landuse","natural","leisure","waterway","barrier","railway") if k in t), None)
        if not kind: continue
        ids = [n for n in w["nodes"] if n in nodes]
        if len(ids) < 2: continue
        xs, ys = proj.ll_many([nodes[n]["lon"] for n in ids], [nodes[n]["lat"] for n in ids])
        closed = ids[0] == ids[-1] and len(ids) >= 4 and kind in ("landuse","natural","leisure") and t.get("area") != "no"
        if closed:
            p = Polygon(list(zip(xs, ys)))
            if not p.is_valid: p = make_valid(p)
            if p.is_empty or p.geom_type not in ("Polygon",) or p.area < 4: continue
            if not proj.inside(*p.representative_point().coords[0]): continue
            areas.append(dict(id=w["id"], kind=kind, value=t[kind], poly=orient(p,1.0), area=round(p.area,1), name=t.get("name")))
        else:
            ln = LineString(list(zip(xs, ys)))
            if ln.length < 0.5 or not proj.inside(*ln.interpolate(.5, normalized=True).coords[0]): continue
            lines.append(dict(id=w["id"], kind=kind, value=t[kind], line=ln, length=round(ln.length,1), name=t.get("name"), tags={k:v for k,v in t.items() if k in ("barrier","fence_type","height","waterway","railway","service")}))
    for n in nodes.values():
        t = n.get("tags")
        if not t: continue
        x, y = proj.ll(n["lon"], n["lat"])
        if not proj.inside(x, y): continue
        h = t.get("highway")
        if h in ("traffic_signals","crossing","bus_stop","stop","street_lamp") or "barrier" in t:
            points.append(dict(id=n["id"], kind=h or "barrier", value=t.get("crossing") or t.get("barrier") or "", x=x, y=y,
                               tags={k:v for k,v in t.items() if k in ("crossing","crossing:signals","traffic_signals","barrier","button_operated","tactile_paving","name")}))
    return areas, lines, points

# ----------------------------------------------------------------------------- stage 4: DEM / elevation
class Dem:
    """Copernicus GLO-30 is a DSM (includes buildings/trees). Ground estimate = low percentile filter + smoothing."""
    def __init__(self, proj):
        self.ok = False; self.proj = proj
        if not DEM_TIF.exists(): return
        import rasterio
        from scipy import ndimage as ndi
        with rasterio.open(DEM_TIF) as ds:
            self.dsm = ds.read(1).astype("float64"); self.tr = ds.transform
        self.ground = ndi.gaussian_filter(ndi.percentile_filter(self.dsm, 5, size=11, mode="nearest"), 2)
        self.ok = True; self.ndi = ndi
    def _rc(self, lon, lat):
        c = (np.asarray(lon) - self.tr.c)/self.tr.a - 0.5; r = (np.asarray(lat) - self.tr.f)/self.tr.e - 0.5
        return np.vstack([r, c])
    def sample(self, lon, lat, which="ground"):
        a = self.ground if which == "ground" else self.dsm
        return self.ndi.map_coordinates(a, self._rc(lon, lat), order=1, mode="nearest")

# ----------------------------------------------------------------------------- stage 5: road graph
def build_graph(roads, rpoints, proj, dem, nodes_raw, stats):
    # node usage across all road ways (vehicle+ped)
    use = collections.Counter()
    for r in roads:
        ids = r["node_ids"]
        for i, n in enumerate(ids):
            use[n] += 2 if (0 < i < len(ids)-1 and False) else 1
        # interior node repeated within same way (loop) handled by Counter
    breaks = {p["id"] for p in rpoints if p["kind"] in ("traffic_signals","crossing")}  # split ways at signals/crossings so they become graph nodes
    breaks &= set(use)
    for r in roads:
        ids = r["node_ids"]; breaks.add(ids[0]); breaks.add(ids[-1])
        for n in ids[1:-1]:
            if use[n] >= 2: breaks.add(n)
    edges = []
    for r in roads:
        ids = r["node_ids"]; start = 0
        for i in range(1, len(ids)):
            if ids[i] in breaks or i == len(ids)-1:
                seg = slice(start, i+1)
                xs, ys = r["xs"][seg], r["ys"][seg]
                if len(xs) >= 2 and (xs[0] != xs[-1] or ys[0] != ys[-1] or len(xs) > 3):
                    ln = LineString(list(zip(xs, ys)))
                    if ln.length >= 0.2:
                        e = {k: r[k] for k in ("way_id","hw","mode","oneway","name","name_bn","surface","lit","sidewalk","layer","bridge","tunnel","roundabout",
                                                "lanes","lane_width","width","maxspeed","sidewalk_width","lanes_src","width_src","maxspeed_src","sidewalk_src")}
                        e.update(u=ids[start], v=ids[i], geom=ln, length=round(ln.length,2)); edges.append(e)
                start = i
    # nodes
    deg, vdeg = collections.Counter(), collections.Counter()
    for e in edges:
        for n in (e["u"], e["v"]):
            deg[n] += 1
            if e["mode"] == "vehicle": vdeg[n] += 1
    pts = {p["id"]: p for p in rpoints}
    gnodes = {}
    for n in deg:
        rn = nodes_raw[n]; x, y = proj.ll(rn["lon"], rn["lat"])
        t = rn.get("tags", {})
        sig = t.get("highway") == "traffic_signals"
        cross = t.get("highway") == "crossing"
        d, vd = deg[n], vdeg[n]
        kind = ("dead_end" if d == 1 else "through" if d == 2 else "junction")
        gnodes[n] = dict(id=n, x=round(x,2), y=round(y,2), lon=rn["lon"], lat=rn["lat"], degree=d, vehicle_degree=vd, kind=kind,
                         clip_edge=not proj.inside(x, y), signalized=sig, crossing=cross, crossing_kind=t.get("crossing"), osm_ele=num(t.get("ele")))
    # elevation
    if dem and dem.ok:
        ids = list(gnodes); lons = [gnodes[i]["lon"] for i in ids]; lats = [gnodes[i]["lat"] for i in ids]
        g = dem.sample(lons, lats, "ground"); s = dem.sample(lons, lats, "dsm")
        for i, gz, sz in zip(ids, g, s): gnodes[i]["z"] = round(float(gz), 2); gnodes[i]["dsm_z"] = round(float(sz), 2)
        stats["elevation_source"] = "Copernicus GLO-30 DSM (30 m), ground = 5th-percentile filter (330 m) + gaussian; NOT survey-grade"
    else:
        for n in gnodes.values(): n["z"] = 0.0; n["dsm_z"] = None
        stats["elevation_source"] = "none (z=0)"
    for e in edges:
        e["z_u"], e["z_v"] = gnodes[e["u"]]["z"], gnodes[e["v"]]["z"]
        e["slope_pct"] = round(100*(e["z_v"]-e["z_u"])/e["length"], 2) if e["length"] > 0 else 0.0
    # QA: unconnected crossings (geometric crossing, no shared node, same layer, neither bridge/tunnel)
    veh = [e for e in edges if e["mode"] == "vehicle"]
    tree = STRtree([e["geom"] for e in veh]); bad, ok_layered = [], 0
    for i, e in enumerate(veh):
        for j in tree.query(e["geom"]):
            if j <= i: continue
            f = veh[j]
            if {e["u"], e["v"]} & {f["u"], f["v"]}: continue
            inter = e["geom"].intersection(f["geom"])
            if inter.is_empty or inter.geom_type not in ("Point","MultiPoint"): continue
            if e["layer"] != f["layer"] or e["bridge"] or f["bridge"] or e["tunnel"] or f["tunnel"]: ok_layered += 1
            else: bad.append((e["way_id"], f["way_id"], [round(inter.x,1), round(inter.y,1)] if inter.geom_type=="Point" else None))
    stats["graph_qa"] = dict(unconnected_same_layer_crossings=len(bad), grade_separated_crossings=ok_layered, examples=bad[:8])
    return gnodes, edges

# ----------------------------------------------------------------------------- stage 6: tiling + output
def tid(ix, iy): return f"{ix:+d}_{iy:+d}"
def tile_of(x, y, T): return int(math.floor(x/T)), int(math.floor(y/T))
def _r(c, n=2): return [round(float(v), n) for v in c]
def geom_json(g):
    m = mapping(g)
    def rr(c):
        if isinstance(c[0], (int,float)): return _r(c)
        return [rr(x) for x in c]
    return {"type": m["type"], "coordinates": rr(m["coordinates"])}
def edge_props(e):
    d = {k: e[k] for k in ("way_id","hw","mode","oneway","name","name_bn","surface","lit","sidewalk","layer","bridge","tunnel","roundabout","lanes","lane_width",
            "width","maxspeed","sidewalk_width","u","v","length","z_u","z_v","slope_pct","lanes_src","width_src","maxspeed_src")}
    d["osm_layer"] = d.pop("layer")   # keep OSM layer; 'layer' is reserved for the feature-class discriminator
    return d

def write_outputs(out, T_, proj, edges, gnodes, blds, areas, lines, pts, stats, bbox, crs):
    import pyarrow as pa, pyarrow.parquet as pq
    out.mkdir(parents=True, exist_ok=True)
    tdir = out/f"tiles_{T_}"; tdir.mkdir(exist_ok=True)
    for f in tdir.glob("*.geojson"): f.unlink()
    tiles = collections.defaultdict(lambda: collections.defaultdict(list))
    cnt = collections.defaultdict(collections.Counter)
    def add(ix, iy, layer, feat):
        tiles[(ix,iy)][layer].append(feat); cnt[(ix,iy)][layer] += 1
    rows = collections.defaultdict(list)
    for e in edges:
        mid = e["geom"].interpolate(0.5, normalized=True); ix, iy = tile_of(mid.x, mid.y, T_); e["tile"] = tid(ix, iy)
        b = e["geom"].bounds; span = sorted({tid(a,c) for a in range(tile_of(b[0],b[1],T_)[0], tile_of(b[2],b[3],T_)[0]+1) for c in range(tile_of(b[0],b[1],T_)[1], tile_of(b[2],b[3],T_)[1]+1)})
        p = edge_props(e); p.update(layer="road", tile=e["tile"], overlaps_tiles=span)
        add(ix, iy, "road", {"type":"Feature","properties":p,"geometry":geom_json(e["geom"])})
        rows["roads"].append(dict(p, overlaps_tiles=",".join(span), wkb=shapely.to_wkb(e["geom"])))
    for n in gnodes.values():
        if n["degree"] == 2 and not (n["signalized"] or n["crossing"]): continue   # pure pass-through nodes are not emitted as intersections
        ix, iy = tile_of(n["x"], n["y"], T_); n["tile"] = tid(ix, iy)
        p = {k: n[k] for k in ("id","degree","vehicle_degree","kind","clip_edge","signalized","crossing","crossing_kind","z","dsm_z")}; p.update(layer="intersection", tile=n["tile"])
        add(ix, iy, "intersection", {"type":"Feature","properties":p,"geometry":{"type":"Point","coordinates":[n["x"],n["y"]]}})
        rows["intersections"].append(dict(p, wkb=shapely.to_wkb(Point(n["x"], n["y"]))))
    for b in blds:
        c = b["poly"].centroid; ix, iy = tile_of(c.x, c.y, T_); b["tile"] = tid(ix, iy)
        p = {k: b[k] for k in ("id","btype","part","area","levels","height","min_height","height_src","informal","name","amenity","roof_shape","material","has_addr","base_z")}
        p.update(layer="building", tile=b["tile"])
        add(ix, iy, "building", {"type":"Feature","properties":p,"geometry":geom_json(b["poly"])})
        rows["buildings"].append(dict(p, wkb=shapely.to_wkb(b["poly"])))
    for a in areas:
        c = a["poly"].representative_point(); ix, iy = tile_of(c.x, c.y, T_)
        p = dict(id=a["id"], kind=a["kind"], value=a["value"], area=a["area"], name=a["name"], layer="area", tile=tid(ix,iy))
        add(ix, iy, "area", {"type":"Feature","properties":p,"geometry":geom_json(a["poly"])}); rows["areas"].append(dict(p, wkb=shapely.to_wkb(a["poly"])))
    for l in lines:
        c = l["line"].interpolate(0.5, normalized=True); ix, iy = tile_of(c.x, c.y, T_)
        p = dict(id=l["id"], kind=l["kind"], value=l["value"], length=l["length"], name=l["name"], layer="line", tile=tid(ix,iy))
        add(ix, iy, "line", {"type":"Feature","properties":dict(p, tags=l["tags"]),"geometry":geom_json(l["line"])}); rows["lines"].append(dict(p, wkb=shapely.to_wkb(l["line"])))
    for q in pts:
        ix, iy = tile_of(q["x"], q["y"], T_)
        p = dict(id=q["id"], kind=q["kind"], value=q["value"], layer="point", tile=tid(ix,iy))
        add(ix, iy, "point", {"type":"Feature","properties":dict(p, tags=q["tags"]),"geometry":{"type":"Point","coordinates":_r([q["x"],q["y"]])}})
        rows["points"].append(dict(p, x=round(q["x"],2), y=round(q["y"],2), wkb=shapely.to_wkb(Point(q["x"], q["y"]))))
    crs_tag = {"type":"name","properties":{"name":f"LOCAL:{crs}-{proj.origin[0]}-{proj.origin[1]}","units":"m"}}
    man_tiles = []
    for (ix, iy), layers in sorted(tiles.items()):
        feats = [f for L in ("road","intersection","building","area","line","point") for f in layers.get(L, [])]
        fc = {"type":"FeatureCollection","crs":crs_tag,"tile":{"id":tid(ix,iy),"ix":ix,"iy":iy,"size_m":T_,"bounds":[ix*T_,iy*T_,(ix+1)*T_,(iy+1)*T_]},"features":feats}
        path = tdir/f"tile_{tid(ix,iy)}.geojson"; path.write_text(json.dumps(fc, separators=(",",":"), ensure_ascii=False))
        man_tiles.append(dict(id=tid(ix,iy), ix=ix, iy=iy, bounds=fc["tile"]["bounds"], file=str(path.relative_to(out)), bytes=path.stat().st_size, counts=dict(cnt[(ix,iy)])))
    # parquet (one file per layer, WKB geometry in local metres, tile column for partition pruning)
    pdir = out/"parquet"; pdir.mkdir(exist_ok=True); psizes = {}
    for layer, rs in rows.items():
        if not rs: continue
        cols = {k: [r.get(k) for r in rs] for k in rs[0].keys()}
        # normalise python types so pyarrow can infer
        tbl = pa.table({k: pa.array(v) for k, v in cols.items()})
        meta = {b"dow:crs": crs.encode(), b"dow:origin_xy": json.dumps(proj.origin).encode(), b"dow:geometry": b"wkb (column 'wkb'), local metres, x=east y=north",
                b"dow:license": b"Contains data from OpenStreetMap contributors, ODbL 1.0"}
        tbl = tbl.replace_schema_metadata({**(tbl.schema.metadata or {}), **meta})
        fp = pdir/f"{layer}.parquet"; pq.write_table(tbl, fp, compression="zstd"); psizes[layer] = fp.stat().st_size
    return man_tiles, psizes, cnt

def tile_stats(blds, edges, T_):
    c = collections.Counter(); r = collections.Counter()
    for b in blds: c[tile_of(b["poly"].centroid.x, b["poly"].centroid.y, T_)] += 1
    for e in edges:
        m = e["geom"].interpolate(0.5, normalized=True); r[tile_of(m.x, m.y, T_)] += 1
    ts = set(c)|set(r)
    return dict(tile_size=T_, tiles=len(ts), buildings_per_tile_max=max(c.values()), buildings_per_tile_mean=round(sum(c.values())/len(ts),1),
                edges_per_tile_max=max(r.values()))

# ----------------------------------------------------------------------------- preview
def preview(path, edges, blds, gnodes, T_, areas, pts):
    import matplotlib; matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Polygon as MP
    from matplotlib.collections import PatchCollection
    fig, ax = plt.subplots(figsize=(13, 10), dpi=110)
    cm = {"yes":"#b9b3a8","house":"#c9b79c","apartments":"#e08a6d","commercial":"#7fb3d5","school":"#82c785"}
    src_col = {"osm_height":"#c0392b","osm_levels":"#e67e22","default_type":"#aab7b8","default_area_class":"#d5dbdb"}
    ps = [MP(list(b["poly"].exterior.coords), closed=True) for b in blds]
    ax.add_collection(PatchCollection(ps, facecolors=[src_col[b["height_src"]] for b in blds], edgecolors="#555", linewidths=0.2))
    for a in areas: ax.add_patch(MP(list(a["poly"].exterior.coords), closed=True, facecolor="#a9dfbf", alpha=.5, edgecolor="none"))
    wd = {"primary":4,"secondary":3,"tertiary":2.4,"residential":1.6,"living_street":1.2,"service":0.9,"unclassified":1.5}
    for e in edges:
        x, y = e["geom"].xy
        ax.plot(x, y, color="#2c3e50" if e["mode"]=="vehicle" else "#c0392b", lw=wd.get(e["hw"].replace("_link",""), 0.7), solid_capstyle="round", alpha=.9)
    for n in gnodes.values():
        if n["vehicle_degree"] >= 3: ax.plot(n["x"], n["y"], "o", ms=2.5, color="#f1c40f", mec="k", mew=.3, zorder=5)
        if n["signalized"]: ax.plot(n["x"], n["y"], "s", ms=7, color="#e74c3c", mec="k", zorder=6)
    xs0, ys0, xs1, ys1 = [], [], [], []
    for e in edges: b = e["geom"].bounds; xs0.append(b[0]); ys0.append(b[1]); xs1.append(b[2]); ys1.append(b[3])
    for b in blds: bb = b["poly"].bounds; xs0.append(bb[0]); ys0.append(bb[1]); xs1.append(bb[2]); ys1.append(bb[3])
    x0, x1, y0, y1 = min(xs0), max(xs1), min(ys0), max(ys1)
    for i in range(math.floor(x0/T_), math.ceil(x1/T_)+1): ax.axvline(i*T_, color="#3498db", lw=.8, ls="--")
    for j in range(math.floor(y0/T_), math.ceil(y1/T_)+1): ax.axhline(j*T_, color="#3498db", lw=.8, ls="--")
    for i in range(math.floor(x0/T_), math.ceil(x1/T_)):
        for j in range(math.floor(y0/T_), math.ceil(y1/T_)): ax.text(i*T_+6, j*T_+6, tid(i,j), color="#2471a3", fontsize=8)
    ax.set_xlim(x0-20, x1+20); ax.set_ylim(y0-20, y1+20); ax.set_aspect("equal")
    ax.set_title(f"Mirpur 10 prototype - local metres, {T_} m tiles. Buildings: red=OSM height, orange=OSM levels, grey=defaulted; red lines=ped; yellow=junctions; red sq=signals\nContains data from OpenStreetMap contributors, ODbL", fontsize=9)
    fig.tight_layout(); fig.savefig(path); plt.close(fig)

# ----------------------------------------------------------------------------- main
def dir_size(p): return sum(f.stat().st_size for f in pathlib.Path(p).rglob("*") if f.is_file())
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--tile", type=int, default=256); ap.add_argument("--crs", default="EPSG:32646")
    ap.add_argument("--refetch", action="store_true"); a = ap.parse_args()
    t_all = time.time(); stats = {"clip_margin_m": CLIP_MARGIN, "bbox_SWNE": BBOX, "crs": a.crs, "tile_size_m": a.tile}
    out = ROOT/"out"
    if a.refetch or not RAW.exists():
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import fetch
        with timed("fetch_overpass"): fetch.fetch(BBOX, str(RAW))
    with timed("fetch_dem"): dem_ok = fetch_dem(BBOX)
    with timed("load"): d, nodes, ways, rels = load()
    stats["osm_base_timestamp"] = d.get("osm3s", {}).get("timestamp_osm_base"); stats["raw_json_bytes"] = RAW.stat().st_size
    stats["raw_elements"] = dict(nodes=len(nodes), ways=len(ways), relations=len(rels))
    proj = Proj(a.crs, BBOX); stats["origin_xy_crs"] = proj.origin; stats["origin_lonlat"] = proj.origin_lonlat
    stats["crs_comparison"] = crs_comparison(BBOX)
    with timed("clean"):
        roads = clean_roads(ways, nodes, proj, stats); blds = clean_buildings(ways, nodes, proj, stats)
        areas, lines, pts = clean_misc(ways, nodes, proj)
    dem = Dem(proj) if dem_ok else None
    with timed("graph"): gnodes, edges = build_graph(roads, pts, proj, dem, nodes, stats)
    # ---- building base elevation (ground estimate; None if no DEM)
    inv = Transformer.from_crs(a.crs, "EPSG:4326", always_xy=True)
    for b in blds:
        if dem and dem.ok:
            c = b["poly"].centroid; lon, lat = inv.transform(c.x+proj.origin[0], c.y+proj.origin[1]); b["base_z"] = round(float(dem.sample([lon],[lat],"ground")[0]), 2)
        else: b["base_z"] = None
    # ---- building QA: overlaps, DSM-vs-levels sanity
    with timed("building_qa"):
        tree = STRtree([b["poly"] for b in blds]); dup = 0; ov = 0
        for i, b in enumerate(blds):
            for j in tree.query(b["poly"]):
                if j <= i: continue
                inter = b["poly"].intersection(blds[j]["poly"]).area
                if inter > 0.5: ov += 1
                if inter > 0.5*min(b["area"], blds[j]["area"]): dup += 1
        stats["building_overlap_pairs_gt0.5m2"] = ov; stats["building_overlap_pairs_gt50pct_of_smaller"] = dup
        if dem and dem.ok:
            tg = [b for b in blds if b["height_src"] == "osm_levels"]
            if len(tg) > 5:
                c = np.array([[b["poly"].centroid.x, b["poly"].centroid.y] for b in tg])
                ll = np.array([Transformer.from_crs(a.crs, "EPSG:4326", always_xy=True).transform(x+proj.origin[0], y+proj.origin[1]) for x, y in c])
                ag = dem.sample(ll[:,0], ll[:,1], "dsm") - dem.sample(ll[:,0], ll[:,1], "ground")
                h = np.array([b["height"] for b in tg])
                stats["dsm_minus_ground_vs_osm_levels_height"] = dict(n=len(tg), pearson_r=round(float(np.corrcoef(ag, h)[0,1]), 3),
                    mean_dsm_minus_ground_m=round(float(ag.mean()),2), mean_osm_height_m=round(float(h.mean()),2))
    with timed("write"): man_tiles, psizes, cnt = write_outputs(out, a.tile, proj, edges, gnodes, blds, areas, lines, pts, stats, BBOX, a.crs)
    with timed("preview"): preview(out/"preview.png", edges, blds, gnodes, a.tile, areas, pts)
    # ---- counts
    ec = collections.Counter(e["hw"] for e in edges)
    stats["roads"] = dict(ways_kept=len(roads), by_class=dict(collections.Counter(r["hw"] for r in roads).most_common()),
                          vehicle_ways=sum(r["mode"]=="vehicle" for r in roads), ped_ways=sum(r["mode"]=="ped" for r in roads),
                          oneway_ways=sum(r["oneway"] for r in roads), bridge_ways=sum(r["bridge"] for r in roads), tunnel_ways=sum(r["tunnel"] for r in roads),
                          layer_nonzero=sum(r["layer"]!=0 for r in roads), total_length_km={m: round(sum(e["length"] for e in edges if e["mode"]==m)/1000,2) for m in ("vehicle","ped")})
    veh = [r for r in roads if r["mode"]=="vehicle"]
    stats["road_tag_completeness_vehicle_ways"] = {k: f"{sum(k in r['tags_present'] for r in veh)}/{len(veh)}" for k in ("lanes","width","maxspeed","oneway","sidewalk","surface","lit","name")}
    stats["graph"] = dict(nodes=len(gnodes), edges=len(edges), edges_by_class=dict(ec.most_common()),
        degree_all=dict(sorted(collections.Counter(n["degree"] for n in gnodes.values()).items())),
        vehicle_degree=dict(sorted(collections.Counter(n["vehicle_degree"] for n in gnodes.values()).items())),
        vehicle_intersections_deg3=sum(n["vehicle_degree"]==3 for n in gnodes.values()), vehicle_intersections_deg4plus=sum(n["vehicle_degree"]>=4 for n in gnodes.values()),
        dead_ends_all=sum(n["degree"]==1 for n in gnodes.values()), dead_ends_at_clip_edge=sum(n["degree"]==1 and n["clip_edge"] for n in gnodes.values()), signalized_graph_nodes=sum(n["signalized"] for n in gnodes.values()),
        crossing_graph_nodes=sum(n["crossing"] for n in gnodes.values()),
        lanes_defaulted_edges=sum(e["lanes_src"]=="default" for e in edges if e["mode"]=="vehicle"), vehicle_edges=sum(e["mode"]=="vehicle" for e in edges),
        z_ground_range=[min(n["z"] for n in gnodes.values()), max(n["z"] for n in gnodes.values())],
        max_abs_edge_slope_pct=max(abs(e["slope_pct"]) for e in edges), edges_gt_8pct_slope=sum(abs(e["slope_pct"])>8 for e in edges))
    stats["point_features"] = dict(collections.Counter(p["kind"] for p in pts))
    stats["areas"] = dict(collections.Counter(f"{x['kind']}={x['value']}" for x in areas)); stats["linear_features"] = dict(collections.Counter(f"{x['kind']}={x['value']}" for x in lines))
    hs = collections.Counter(b["height_src"] for b in blds)
    stats["buildings"] = dict(count=len(blds), parts=sum(b["part"] for b in blds), by_type=dict(collections.Counter(b["btype"] for b in blds).most_common()),
        height_src=dict(hs), with_osm_height_or_levels=hs["osm_height"]+hs["osm_levels"], defaulted=hs["default_type"]+hs["default_area_class"],
        informal_small_flag=sum(b["informal"] for b in blds), total_footprint_m2=round(sum(b["area"] for b in blds)),
        area_percentiles_m2={p: round(float(np.percentile([b["area"] for b in blds], p)),1) for p in (5,25,50,75,95,99)},
        height_percentiles_m={p: round(float(np.percentile([b["height"] for b in blds], p)),1) for p in (5,25,50,75,95)},
        footprint_coverage_pct_of_bbox=None, with_name=sum(bool(b["name"]) for b in blds), with_addr=sum(b["has_addr"] for b in blds),
        roof_shape_tag=sum(bool(b["roof_shape"]) for b in blds), osm_levels_hist=dict(sorted(collections.Counter(b["levels"] for b in blds if b["height_src"]=="osm_levels").items())))
    sw = Transformer.from_crs("EPSG:4326", a.crs, always_xy=True); s,w_,n,e_ = BBOX
    x0, y0 = sw.transform(w_, s); x1, y1 = sw.transform(e_, n); bbox_area = (x1-x0)*(y1-y0)
    stats["bbox_area_km2"] = round(bbox_area/1e6, 3); stats["buildings"]["footprint_coverage_pct_of_bbox"] = round(100*stats["buildings"]["total_footprint_m2"]/bbox_area, 1)
    stats["buildings"]["density_per_km2"] = round(len(blds)/(bbox_area/1e6))
    bb = box(x0-proj.origin[0], y0-proj.origin[1], x1-proj.origin[0], y1-proj.origin[1])
    allb = shapely.union_all([e["geom"] for e in edges]+[b["poly"] for b in blds]).bounds
    stats["data_extent_local_m"] = dict(bbox=[round(v) for v in bb.bounds], data=[round(v) for v in allb],
        note="Overpass returns whole ways touching the bbox; roads trimmed at node granularity to bbox+margin, buildings/areas/points kept if centroid within bbox+margin")
    stats["inside_bbox"] = dict(vehicle_length_km=round(sum(e["geom"].intersection(bb).length for e in edges if e["mode"]=="vehicle")/1000, 2),
        buildings_centroid_inside=sum(bb.contains(b["poly"].centroid) for b in blds), edges_midpoint_inside=sum(bb.contains(e["geom"].interpolate(.5, normalized=True)) for e in edges))
    stats["tiles"] = dict(main=dict(size=a.tile, count=len(man_tiles), files_bytes=sum(t["bytes"] for t in man_tiles)),
                          alt_sizes={str(s_): tile_stats(blds, edges, s_) for s_ in (128, 256, 512)})
    stats["parquet_bytes"] = psizes; stats["out_dir_bytes"] = dir_size(out)
    T["total"] = round(time.time()-t_all, 2); stats["runtime_s"] = T
    manifest = dict(name="dhaka-open-world-worldgen-prototype", format_version="0.1", generated_utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        source=dict(osm_overpass_snapshot=stats["osm_base_timestamp"], endpoint=(CACHE/"endpoint_used.txt").read_text().strip() if (CACHE/"endpoint_used.txt").exists() else None,
                    attribution="Contains data from OpenStreetMap contributors, ODbL 1.0", licence_status="ODbL; boundary/licence confirmation from Geo Researcher PENDING",
                    dem="Copernicus GLO-30 DSM (ESA/Copernicus; check licence terms)"),
        bbox_SWNE=BBOX, crs=dict(projected=a.crs, origin_xy=proj.origin, origin_lonlat=proj.origin_lonlat, axes="x=east, y=north, z=up, metres (local = projected - origin)"),
        tile=dict(size_m=a.tile, indexing="ix=floor(x/size), iy=floor(y/size) in local coords; id=f'{ix:+d}_{iy:+d}'", ownership="roads by edge midpoint, buildings by centroid, areas by representative point; features are never clipped"),
        counts=dict(road_edges=len(edges), graph_nodes=len(gnodes), intersections_emitted=sum(n.get("tile") is not None for n in gnodes.values()), buildings=len(blds), areas=len(areas), lines=len(lines), points=len(pts), tiles=len(man_tiles)),
        tiles=man_tiles)
    (out/"manifest.json").write_text(json.dumps(manifest, indent=1)); (out/"stats.json").write_text(json.dumps(stats, indent=1, default=str))
    print(json.dumps(stats, indent=1, default=str))
if __name__ == "__main__": main()
