"""
Road-graph export v1 for the Vehicle/Traffic consumer (engine-neutral JSON chunks).
Contract: docs/architecture/road-graph-export-feasibility.md section 'Agreed v1 contract'.
Run:  python tools/worldgen/road_graph_export.py [--chunk 256] [--halo 48] [--osm out/cache/raw_overpass_v2.json] [--out-dir out/road_graph]
Reads the extended Overpass cache (restrictions, give_way, traffic_calming, extra POIs), reuses dow_pipeline's
clean/projection/graph stages, and writes out/road_graph/{graph_manifest.json, chunk_<ix>_<iy>.json, overlay_obstacles.json}.
Nothing here is committed; everything lands in out/ (gitignored). Data: Contains data from OpenStreetMap contributors, ODbL 1.0.
"""
import argparse, collections, json, math, pathlib, sys, time
import numpy as np
import shapely
from shapely.geometry import LineString, MultiPoint, Point, Polygon, box
from shapely.geometry.polygon import orient
from shapely.strtree import STRtree
from pyproj import Transformer

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import dow_pipeline as P

ROOT = P.ROOT
SCHEMA = "dow-road-graph/1"
OVERLAY_DIR = pathlib.Path(__file__).resolve().parent/"overlays"
CONTROL_ENUM = ["uncontrolled", "give_way", "stop", "signal", "police", "roundabout"]   # 'police' = hand-authored overlay only, never emitted from OSM
CHUNK_M, HALO_M = 256.0, 48.0
SNAP_MAX_M = 25.0            # POI -> edge snap radius
ALLEY_MAX_WIDTH_M = 4.5      # heuristic: local/service edge whose usable width <= this is flagged alley (alley_src="heuristic"); service=alley is an OSM tag
CLEARANCE_REVIEW_BAND_M = (3.0, 8.0)   # OSM maxheight outside this band is flagged for review (not dropped)
CLASS_OF = {"motorway": "motorway", "trunk": "arterial", "primary": "arterial", "secondary": "collector", "tertiary": "collector",
            "unclassified": "local", "residential": "local", "living_street": "local", "service": "service", "road": "local"}
SURFACE_OF = {"asphalt": "asphalt_good", "paved": "asphalt_good", "concrete": "concrete", "concrete:plates": "concrete", "concrete:lanes": "concrete",
              "paving_stones": "brick", "sett": "brick", "cobblestone": "brick", "brick": "brick", "unpaved": "dirt", "dirt": "dirt", "ground": "dirt",
              "grass": "dirt", "sand": "dirt", "gravel": "dirt", "mud": "dirt", "compacted": "dirt", "fine_gravel": "dirt"}
SIDEWALK_L = {"left", "both", "yes"}; SIDEWALK_R = {"right", "both", "yes"}
ACCESS_KEYS = ("access", "motor_vehicle", "motorcar", "hgv", "psv", "bus", "foot", "bicycle", "motorcycle")

# ----------------------------------------------------------------------------- id packing (documented in the contract)
# directed-edge id  = (osm_way_id << 20) | (seg_pos << 1) | dir        (positive int64, < 2**53 so it is also exact in JSON/JS doubles)
#   osm_way_id : OSM way id (asserted < 2**33)
#   seg_pos    : 0-based index, in the OSM way's node list (original order), of the lower-index end node of the segment (asserted < 2**19; OSM max is 2000 nodes/way)
#   dir        : 0 = travel along the OSM node order, 1 = travel against it (oneway=-1 ways only have dir 1)
# junction/node id = the OSM node id of the graph node (stable while the node exists)
def edge_id(way, seg, d):
    assert 0 < way < (1 << 33) and 0 <= seg < (1 << 19) and d in (0, 1), (way, seg, d)
    return (way << 20) | (seg << 1) | d
def flip_ov(dd): return dd == 1
def unpack_edge_id(i): return i >> 20, (i >> 1) & 0x7FFFF, i & 1

def r2(v): return round(float(v), 2)
def tags_of(nodes, n): return (nodes.get(n) or {}).get("tags") or {}

# ----------------------------------------------------------------------------- load (extended cache)
def load_ext(path):
    d = json.loads(pathlib.Path(path).read_text())
    nodes, ways, rels = {}, {}, {}
    for e in d["elements"]:
        if e["type"] == "node":
            if e["id"] not in nodes or e.get("tags"): nodes[e["id"]] = e
        elif e["type"] == "way":
            if e["id"] not in ways or e.get("tags"): ways[e["id"]] = e      # 'out skel' copies of relation-member ways carry no tags: keep the tagged copy
        else: rels[e["id"]] = e
    return d, nodes, ways, rels

# ----------------------------------------------------------------------------- positions (stable segment index)
def assign_positions(edges, ways):
    """For each pipeline edge find its start position in the ORIGINAL OSM node list (handles oneway=-1 reversal, clip runs, duplicate removal)."""
    byway = collections.defaultdict(list)
    for k, e in enumerate(edges): byway[e["way_id"]].append(k)
    for wid, ks in byway.items():
        w = ways[wid]; t = w["tags"]; nl = w["nodes"]; n = len(nl)
        rev = P.parse_oneway(t, t["highway"]) == "reverse"
        seq = nl[::-1] if rev else nl
        cur = 0
        for k in ks:
            e = edges[k]
            i = seq.index(e["u"], cur); j = seq.index(e["v"], i + 1)
            cur = j
            oi, oj = ((n - 1 - i), (n - 1 - j)) if rev else (i, j)
            e["_seg"] = min(oi, oj); e["_rev"] = rev

# ----------------------------------------------------------------------------- edges
def load_edge_overrides(path):
    """Hand-authored per-edge widths: {version:1, edges:[{osm_way_id, dir:null|0|1, widthL_m, widthR_m, source, verified}]}. Missing file = none."""
    p = pathlib.Path(path)
    if not p.exists(): return {}, dict(path=str(p), present=False)
    d = json.loads(p.read_text()); res = {}
    assert d.get("version") == 1 and isinstance(d.get("edges"), list), "edge_overrides: version 1 + edges[] required"
    for o in d["edges"]:
        for k in ("osm_way_id", "widthL_m", "widthR_m", "source"): assert k in o, f"edge_overrides entry missing {k}"
        res[(o["osm_way_id"], o.get("dir"))] = dict(widthL=r2(o["widthL_m"]), widthR=r2(o["widthR_m"]), source=o["source"], verified=bool(o.get("verified", False)))
    return res, dict(path=str(p), present=True, entries=len(res))

def mk_edges(vedges, ways, nodes, proj, dem, crs, alley_max, overrides=None):
    overrides = overrides or {}
    inv = Transformer.from_crs(crs, "EPSG:4326", always_xy=True)
    out = []; stats = collections.Counter(); spacing = []
    for e in vedges:
        w = ways[e["way_id"]]; t = w["tags"]; hw = e["hw"]; base = hw[:-5] if hw.endswith("_link") else hw
        d = P.ROAD_DEF.get(base, P.ROAD_DEF["unclassified"])
        cx = np.array([c[0] for c in e["geom"].coords]); cy = np.array([c[1] for c in e["geom"].coords])
        if dem and dem.ok:
            lon, lat = inv.transform(cx + proj.origin[0], cy + proj.origin[1]); cz = np.round(dem.sample(lon, lat, "ground"), 2)
        else: cz = np.zeros(len(cx))
        stored = [[r2(x), r2(y), float(z)] for x, y, z in zip(cx, cy, cz)]
        for a, b_ in zip(stored[:-1], stored[1:]): spacing.append(math.hypot(b_[0]-a[0], b_[1]-a[1]))
        oneway, rev = bool(e["oneway"]), bool(e["_rev"])
        # usable carriageway width (kerb to kerb) - constant per edge, split evenly about the stored centreline
        if e["width_src"] == "osm": wsrc = "osm_width"
        elif e["lanes_src"] == "osm": wsrc = "osm_lanes_x_class_lane_width"
        else: wsrc = "class_default"
        W = float(e["width"]); wl = wr = r2(W / 2)
        svc = t.get("service"); is_alley_tag = (hw == "service" and svc == "alley")
        if is_alley_tag: cls = "alley"
        else: cls = CLASS_OF.get(base, "local")
        local_like = cls in ("local", "service", "alley")
        is_alley = bool(is_alley_tag or (local_like and W <= alley_max)); alley_src = "osm_tag" if is_alley_tag else "heuristic"
        mh = P.num(t.get("maxheight")); clr = r2(mh) if mh is not None else None
        sw = t.get("sidewalk"); swd = d[4]
        def foot(side_set): return (r2(swd) if (sw in side_set and swd > 0) else 0.0) if sw is not None else None
        fl, fr = foot(SIDEWALK_L), foot(SIDEWALK_R)           # relative to OSM way direction
        sw_src = "osm_tag_x_class_default_width" if sw is not None else "unknown"
        surf = t.get("surface"); surf_enum = SURFACE_OF.get(surf, "unknown") if surf else "unknown"
        acc = {k: t[k] for k in ACCESS_KEYS if k in t}
        length = float(e["length"])
        for travel_rev in ([rev] if oneway else [rev, not rev]):          # directed edges that exist
            dd = 1 if travel_rev else 0
            pts = stored if travel_rev == rev else stored[::-1]
            flip = (dd == 1)                                                 # travel against OSM node order => left/right swap for OSM-relative tags
            f_l, f_r = (fr, fl) if flip else (fl, fr)
            frm, to = (e["u"], e["v"]) if travel_rev == rev else (e["v"], e["u"])
            dz = pts[-1][2] - pts[0][2]
            rec = dict(id=edge_id(e["way_id"], e["_seg"], dd), osm_way_id=e["way_id"], seg_pos=e["_seg"], dir=dd, **{"from": frm, "to": to},
                       pair_id=None, class_=cls, osm_highway=hw, one_way=oneway, length_m=r2(length), centerline=pts,
                       widthL=wl, widthR=wr, widthL_src=wsrc, widthR_src=wsrc, width_override=None,
                       nominal_lanes=int(e["lanes"]), lanes_src=e["lanes_src"], speed_limit_kph=int(round(e["maxspeed"])), speed_src=e["maxspeed_src"],
                       surface=surf_enum, osm_surface=surf, surface_src="osm_tag" if surf else "none",
                       surface_condition_src="assumed_good_no_smoothness_tag" if surf_enum == "asphalt_good" else "none",
                       slope_pct=round(100 * dz / length, 2) if length > 0 else 0.0,
                       footpath_l_m=f_l, footpath_r_m=f_r, footpath_src=sw_src,
                       is_alley=is_alley, alley_src=alley_src, is_link=hw.endswith("_link"), is_roundabout=bool(e["roundabout"]),
                       is_bridge=bool(e["bridge"]), is_tunnel=bool(e["tunnel"]), osm_layer=int(e["layer"]),
                       clearance_m=clr, clearance_src="osm_maxheight" if clr is not None else "none",
                       clearance_review=bool(clr is not None and not (CLEARANCE_REVIEW_BAND_M[0] <= clr <= CLEARANCE_REVIEW_BAND_M[1])),
                       lane_markings=t.get("lane_markings", "unknown"), osm_access=acc, name=e["name"], _geom=e["geom"], _mid=None)
            rec["class"] = rec.pop("class_")
            ov = overrides.get((e["way_id"], dd)) or overrides.get((e["way_id"], None))
            if ov:
                f = dict(ov)
                if flip_ov(dd): f["widthL"], f["widthR"] = ov["widthR"], ov["widthL"]   # authored relative to OSM way direction -> travel direction
                rec["width_override"] = f
            out.append(rec)
        stats[f"class:{cls}"] += 1
    byid = {r["id"]: r for r in out}
    assert len(byid) == len(out), "duplicate directed-edge id"
    for r in out:      # pair ids
        if not r["one_way"]:
            r["pair_id"] = edge_id(r["osm_way_id"], r["seg_pos"], 1 - r["dir"])
            assert r["pair_id"] in byid
    return out, dict(stats), spacing

# ----------------------------------------------------------------------------- nodes / junctions
def junction_polygon(node_xy, inc_edges, w_of):
    """v1 approximation: convex hull of the node and, for every incident edge, the two kerb points at distance R along the edge.
    R = clamp(half widest incident width + 3 m, 5, 25 m), shortened to 45% of a short edge. NOT a mesh; consumers may rebuild better ones."""
    maxw = max(w_of(e) for e, _ in inc_edges); R = min(25.0, max(5.0, maxw / 2 + 3.0)); pts = [node_xy]
    for e, at_start in inc_edges_pairs(inc_edges):
        g = e["geom"]; L = g.length; d = min(R, 0.45 * L)
        s = d if at_start else L - d
        p = g.interpolate(s); q = g.interpolate(min(L, s + 0.5)) if at_start else g.interpolate(max(0.0, s - 0.5))
        tx, ty = (q.x - p.x, q.y - p.y); n_ = math.hypot(tx, ty) or 1.0; nx, ny = -ty / n_, tx / n_
        hw_ = w_of(e) / 2
        pts += [(p.x + nx * hw_, p.y + ny * hw_), (p.x - nx * hw_, p.y - ny * hw_)]
    h = MultiPoint(pts).convex_hull
    if h.geom_type != "Polygon" or h.area < 1.0: h = Point(node_xy).buffer(2.0)
    h = orient(h, 1.0)
    return [[r2(x), r2(y)] for x, y in list(h.exterior.coords)[:-1]]
def inc_edges_pairs(inc): return inc    # list of (edge, at_start)

def mk_nodes(base_edges, gnodes, nodes, ext_nodes_tags, dem_ok):
    inc = collections.defaultdict(list)       # node -> [(undirected edge, at_start)]
    for e in base_edges:
        inc[e["u"]].append((e, True)); inc[e["v"]].append((e, False))
    out = {}; noctl = collections.Counter()
    for n, lst in inc.items():
        g = gnodes[n]; tg = ext_nodes_tags.get(n, {}) ; hwt = tg.get("highway")
        rb = any(e["roundabout"] for e, _ in lst)
        if rb: ctl, src = "roundabout", "osm_junction_roundabout"
        elif hwt == "traffic_signals": ctl, src = "signal", "osm_highway_traffic_signals"
        elif hwt == "stop": ctl, src = "stop", "osm_highway_stop"
        elif hwt == "give_way": ctl, src = "give_way", "osm_highway_give_way"
        else: ctl, src = "uncontrolled", "default"
        vd = len(lst); kind = "dead_end" if vd == 1 else "through" if vd == 2 else "junction"
        poly = None
        if vd >= 3 or (vd == 2 and ctl != "uncontrolled"):
            poly = junction_polygon((g["x"], g["y"]), lst, lambda e: float(e["width"]))
        out[n] = dict(id=n, x=r2(g["x"]), y=r2(g["y"]), z=float(g["z"]), kind=kind, vehicle_degree=vd, control=ctl, control_src=src,
                      signal_manned=(tg.get("traffic_signals") == "manned"), control_direction=tg.get("direction") if hwt in ("stop", "give_way") else None,
                      clip_edge=bool(g["clip_edge"]), polygon=poly, polygon_src="convex_hull_v1" if poly else None, in_edge_ids=[], out_edge_ids=[])
    return out

# ----------------------------------------------------------------------------- POIs (snapped as edge, s, side)
def mk_pois(proj, vedges_base, dedges, ext_nodes, ways, max_snap):
    geoms = [e["geom"] for e in vedges_base]; tree = STRtree(geoms)
    by_key = {(r["osm_way_id"], r["seg_pos"], r["dir"]): r for r in dedges}
    cand = []   # (osm_id, osm_type, type, subtype, x, y, tags)
    for n in ext_nodes.values():
        t = n.get("tags") or {}
        if not t: continue
        x, y = proj.ll(n["lon"], n["lat"])
        if not proj.inside(x, y): continue
        hw = t.get("highway"); pt = t.get("public_transport")
        if hw == "bus_stop" or (pt in ("stop_position", "platform") and t.get("bus") == "yes"):
            cand.append((n["id"], "node", "bus_stop", pt or "bus_stop", x, y, t))
        elif pt in ("stop_position", "platform"): cand.append((n["id"], "node", "public_transport_other", pt, x, y, t))
        if hw == "crossing": cand.append((n["id"], "node", "crossing", t.get("crossing", "unknown"), x, y, t))
        if "traffic_calming" in t: cand.append((n["id"], "node", "traffic_calming", t["traffic_calming"], x, y, t))
        if t.get("railway") == "level_crossing": cand.append((n["id"], "node", "level_crossing", "level_crossing", x, y, t))
        if t.get("amenity") in ("fuel", "taxi", "bus_station", "parking", "marketplace"): cand.append((n["id"], "node", "amenity", t["amenity"], x, y, t))
        if hw == "mini_roundabout": cand.append((n["id"], "node", "mini_roundabout", "mini_roundabout", x, y, t))
    for w in ways.values():
        t = w.get("tags") or {}
        if not t or "highway" in t and "traffic_calming" not in t: continue
        kind = None
        if "traffic_calming" in t: kind = ("traffic_calming", t["traffic_calming"])
        elif t.get("amenity") in ("fuel", "taxi", "bus_station", "parking", "marketplace"): kind = ("amenity", t["amenity"])
        if not kind: continue
        ids = [i for i in w["nodes"] if i in ext_nodes]
        if len(ids) < 2: continue
        xs, ys = proj.ll_many([ext_nodes[i]["lon"] for i in ids], [ext_nodes[i]["lat"] for i in ids])
        p = LineString(list(zip(xs, ys))).centroid if (ids[0] != ids[-1] or len(ids) < 4) else Polygon(list(zip(xs, ys))).representative_point()
        if proj.inside(p.x, p.y): cand.append((w["id"], "way", kind[0], kind[1], p.x, p.y, t))
    out, unsnapped = [], collections.Counter()
    for oid, otype, typ, sub, x, y, t in sorted(cand, key=lambda c: (c[2], c[0])):
        pt = Point(x, y); hit = tree.query_nearest(pt, max_distance=max_snap, all_matches=False)
        if len(hit) == 0: unsnapped[typ] += 1; continue
        e = vedges_base[int(hit[0])]; g = e["geom"]; s = g.project(pt); dist = g.distance(pt)
        p0, p1 = g.interpolate(max(0.0, s - 0.5)), g.interpolate(min(g.length, s + 0.5))
        cp = (p1.x - p0.x) * (y - p0.y) - (p1.y - p0.y) * (x - p0.x)
        side = "center" if dist < 0.5 else ("left" if cp > 0 else "right")      # relative to the STORED geometry direction
        rev = bool(e["_rev"]); dir0 = 1 if rev else 0                          # directed edge that follows the stored geometry
        two_way = not e["oneway"]
        use_dir, use_s, use_side = dir0, s, side
        if two_way and side == "right":                                          # LHT: choose the direction for which the POI is on the near (left) kerb
            use_dir, use_s, use_side = 1 - dir0, g.length - s, "left"
        elif not two_way and rev is False: pass
        rec = by_key[(e["way_id"], e["_seg"], use_dir)]
        opp = by_key.get((e["way_id"], e["_seg"], 1 - use_dir))
        out.append(dict(osm_id=oid, osm_type=otype, type=typ, subtype=sub, name=t.get("name:en") or t.get("name"), edge=rec["id"],
                        edge_opposite=opp["id"] if opp else None, s_m=r2(use_s), side=use_side, offset_m=r2(dist),
                        snap_quality="ok" if dist <= 12.0 else "far", x=r2(x), y=r2(y),
                        tags={k: t[k] for k in ("shelter", "bench", "lit", "crossing", "crossing:island", "crossing_ref", "kerb", "traffic_calming", "direction", "capacity", "amenity", "network", "ref") if k in t}))
    return out, dict(unsnapped)

# ----------------------------------------------------------------------------- restrictions
def mk_restrictions(rels, dedges, nodes, clip_nodes):
    ends_at = collections.defaultdict(list); starts_at = collections.defaultdict(list)
    for r in dedges:
        ends_at[(r["osm_way_id"], r["to"])].append(r["id"]); starts_at[(r["osm_way_id"], r["from"])].append(r["id"])
    out, unresolved = [], collections.Counter(); seen = collections.Counter()
    for rel in rels.values():
        t = rel.get("tags") or {}
        if not t.get("type", "").startswith("restriction"): continue
        rkeys = [k for k in t if k == "restriction" or k.startswith("restriction:")]
        val = t.get("restriction") or (t.get(rkeys[0]) if rkeys else None)
        seen[t.get("type")] += 1
        mem = rel.get("members", [])
        fr = [m for m in mem if m["role"] == "from" and m["type"] == "way"]; to = [m for m in mem if m["role"] == "to" and m["type"] == "way"]
        via = [m for m in mem if m["role"] == "via"]
        rec = dict(osm_relation_id=rel["id"], type=t.get("type"), restriction=val, except_=t.get("except"), conditional=any(":conditional" in k or k == "day_on" or k == "hour_on" for k in t),
                   from_way=fr[0]["ref"] if fr else None, to_way=to[0]["ref"] if to else None, via=[dict(type=m["type"], ref=m["ref"]) for m in via],
                   from_edge=None, to_edge=None, via_node=None, resolved=False, unresolved_reason=None)
        rec["except"] = rec.pop("except_")
        why = None
        if not fr or not to or not val: why = "malformed_members_or_value"
        elif len(via) != 1: why = "no_via" if not via else "multiple_via"
        elif via[0]["type"] != "node": why = "via_is_way_not_supported_v1"
        else:
            vn = via[0]["ref"]; rec["via_node"] = vn
            fe = ends_at.get((fr[0]["ref"], vn), []); te = starts_at.get((to[0]["ref"], vn), [])
            if vn not in clip_nodes: why = "via_node_not_in_exported_graph"
            elif not fe: why = "from_way_has_no_directed_edge_ending_at_via"
            elif not te: why = "to_way_has_no_directed_edge_starting_at_via"
            else:
                if len(fe) > 1 or len(te) > 1: why = "ambiguous_multiple_edges"     # e.g. loop; keep first, flag
                rec["from_edge"], rec["to_edge"] = fe[0], te[0]
                rec["resolved"] = True; rec["unresolved_reason"] = why if why == "ambiguous_multiple_edges" else None; why = None if why == "ambiguous_multiple_edges" else why
        if why: rec["unresolved_reason"] = why
        out.append(rec)
        if why: unresolved[why] += 1
    return out, dict(seen), dict(unresolved)

# ----------------------------------------------------------------------------- overlay (hand-authored obstacles; never invented)
def load_overlay(path, proj):
    p = pathlib.Path(path)
    if not p.exists(): return [], dict(path=str(p), present=False)
    d = json.loads(p.read_text()); errs = validate_overlay(d)
    if errs: raise SystemExit("obstacle overlay invalid: " + "; ".join(errs[:6]))
    fwd = Transformer.from_crs("EPSG:4326", proj.crs, always_xy=True); res = []; skipped = 0
    for o in d["obstacles"]:
        if o.get("illustrative_only"): skipped += 1; continue
        ring = o["polygon"]
        if o.get("polygon_crs", "local") == "EPSG:4326":
            ring = [[v - proj.origin[i] for i, v in enumerate(fwd.transform(lon, lat))] for lon, lat in ring]
        poly = Polygon(ring)
        res.append(dict(o, polygon=[[r2(x), r2(y)] for x, y in ring], polygon_crs="local", _poly=poly))
    return res, dict(path=str(p), present=True, version=d.get("version"), obstacles=len(res), illustrative_skipped=skipped)
OBST_KINDS = {"viaduct_deck", "pier", "overhead_structure", "other"}
def validate_overlay(d):
    e = []
    if not isinstance(d, dict) or d.get("version") != 1: e.append("version must be 1")
    if not isinstance(d.get("obstacles"), list): return e + ["obstacles must be a list"]
    for i, o in enumerate(d["obstacles"]):
        pre = f"obstacles[{i}]"
        for k in ("id", "kind", "polygon", "blocks_vehicles", "clearance_m", "source", "verified"):
            if k not in o: e.append(f"{pre}.{k} missing")
        if o.get("kind") not in OBST_KINDS: e.append(f"{pre}.kind not in {sorted(OBST_KINDS)}")
        if not (isinstance(o.get("polygon"), list) and len(o.get("polygon", [])) >= 3): e.append(f"{pre}.polygon needs >=3 points")
        c = o.get("clearance_m")
        if c is not None and not isinstance(c, (int, float)): e.append(f"{pre}.clearance_m must be number or null")
        if o.get("polygon_crs", "local") not in ("local", "EPSG:4326"): e.append(f"{pre}.polygon_crs must be local or EPSG:4326")
        if not o.get("illustrative_only") and not o.get("source"): e.append(f"{pre}.source required for real entries")
    return e

# ----------------------------------------------------------------------------- chunking
def tid(ix, iy): return f"{ix:+d}_{iy:+d}"
def build_chunks(dedges, nodes_out, pois, restr, obstacles, C, H):
    base_of = {}                                  # undirected key -> owner chunk by midpoint
    for r in dedges:
        g = r["_geom"]; m = g.interpolate(0.5, normalized=True); r["_owner"] = (int(math.floor(m.x / C)), int(math.floor(m.y / C)))
    edge_by_id = {r["id"]: r for r in dedges}
    ids_all = [(r["_geom"].bounds, r["id"]) for r in dedges]
    etree = STRtree([r["_geom"] for r in dedges])
    ntree_pts = list(nodes_out.values())
    poly_nodes = {n["id"]: Polygon(n["polygon"]) for n in nodes_out.values() if n["polygon"]}
    pn_ids = list(poly_nodes); ptree = STRtree([poly_nodes[i] for i in pn_ids]) if pn_ids else None
    keys = set(r["_owner"] for r in dedges) | {(int(math.floor(n["x"] / C)), int(math.floor(n["y"] / C))) for n in nodes_out.values()}
    poi_pts = [Point(p["x"], p["y"]) for p in pois]
    chunks = {}
    for (ix, iy) in sorted(keys):
        b = box(ix * C, iy * C, (ix + 1) * C, (iy + 1) * C); hb = box(ix * C - H, iy * C - H, (ix + 1) * C + H, (iy + 1) * C + H)
        eset = {r["id"] for r in dedges if r["_owner"] == (ix, iy)}
        owned = set(eset)
        eset |= {dedges[int(k)]["id"] for k in etree.query(hb, predicate="intersects")}
        jset = set()
        if ptree is not None: jset = {pn_ids[int(k)] for k in ptree.query(hb, predicate="intersects")}
        pset = [i for i, pp in enumerate(poi_pts) if hb.contains(pp)]
        for _ in range(4):                                         # closure to a fixed point
            n0 = (len(eset), len(jset))
            for i in pset: eset.add(pois[i]["edge"])
            for j in jset:
                n = nodes_out[j]; eset.update(n["in_edge_ids"]); eset.update(n["out_edge_ids"])
            for rr in restr:
                if rr["resolved"] and rr["via_node"] in jset or (rr["resolved"] and (rr["from_edge"] in eset and rr["to_edge"] in eset)):
                    eset.add(rr["from_edge"]); eset.add(rr["to_edge"]); jset.add(rr["via_node"])
            for i in list(eset):
                jset.add(edge_by_id[i]["from"]); jset.add(edge_by_id[i]["to"])
            if n0 == (len(eset), len(jset)): break
        chunks[(ix, iy)] = dict(bounds=b.bounds, halo_bounds=hb.bounds, owned=owned, halo=eset - owned, edges=eset, nodes=jset,
                                owned_nodes={j for j in jset if (int(math.floor(nodes_out[j]["x"] / C)), int(math.floor(nodes_out[j]["y"] / C))) == (ix, iy)},
                                pois=[pois[i] for i in pset if pois[i]["edge"] in eset],
                                restr=[rr for rr in restr if rr["resolved"] and rr["from_edge"] in eset and rr["to_edge"] in eset and rr["via_node"] in jset],
                                obstacles=[o for o in obstacles if hb.intersects(o["_poly"])])
    return chunks

def public(rec):
    return {k: v for k, v in rec.items() if not k.startswith("_")}

def lht_roundabout_check(ways, nodes, proj):
    res = []
    for w in ways.values():
        t = w.get("tags", {})
        if t.get("junction") in ("roundabout", "circular") and w["nodes"][0] == w["nodes"][-1] and all(n in nodes for n in w["nodes"]):
            xs, ys = proj.ll_many([nodes[n]["lon"] for n in w["nodes"]], [nodes[n]["lat"] for n in w["nodes"]])
            a = 0.5 * sum(xs[i] * ys[i + 1] - xs[i + 1] * ys[i] for i in range(len(xs) - 1))
            res.append(dict(way_id=w["id"], oneway=t.get("oneway"), travel="clockwise" if a < 0 else "counterclockwise", lht_expected="clockwise"))
    return res

# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chunk", type=float, default=CHUNK_M); ap.add_argument("--halo", type=float, default=HALO_M)
    ap.add_argument("--osm", default=str(ROOT/"out/cache/raw_overpass_v2.json")); ap.add_argument("--crs", default="EPSG:32646")
    ap.add_argument("--out-dir", default=str(ROOT/"out/road_graph")); ap.add_argument("--overlay", default=str(OVERLAY_DIR/"obstacle_overlay.json")); ap.add_argument("--edge-overrides", default=str(OVERLAY_DIR/"edge_overrides.json"))
    ap.add_argument("--alley-max-width", type=float, default=ALLEY_MAX_WIDTH_M); ap.add_argument("--snap-max", type=float, default=SNAP_MAX_M)
    a = ap.parse_args(); T0 = time.time(); out = pathlib.Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    for f in out.glob("chunk_*.json"): f.unlink()
    if not pathlib.Path(a.osm).exists(): sys.exit(f"missing {a.osm}: run  python tools/worldgen/fetch.py --extended")
    d, nodes, ways, rels = load_ext(a.osm)
    proj = P.Proj(a.crs, P.BBOX); st = {}
    roads = P.clean_roads(ways, nodes, proj, st); areas, lines, pts = P.clean_misc(ways, nodes, proj)
    # split the graph also at stop/give_way nodes so they become graph nodes (the v1 pipeline splits at signals and crossings only)
    ctl_ids = {n["id"] for n in nodes.values() if (n.get("tags") or {}).get("highway") in ("stop", "give_way")}
    pts_x = list(pts) + [dict(id=i, kind="traffic_signals") for i in ctl_ids]
    dem = P.Dem(proj) if P.fetch_dem(P.BBOX) else None
    gst = {}; gnodes, edges = P.build_graph(roads, pts_x, proj, dem, nodes, gst)
    veh = [e for e in edges if e["mode"] == "vehicle"]
    assign_positions(veh, ways)
    ovr, ovr_info = load_edge_overrides(a.edge_overrides)
    dedges, estats, spacing = mk_edges(veh, ways, nodes, proj, dem, a.crs, a.alley_max_width, ovr)
    tagmap = {i: (n.get("tags") or {}) for i, n in nodes.items() if n.get("tags")}
    nodes_out = mk_nodes(veh, gnodes, nodes, tagmap, bool(dem and dem.ok))
    for r in dedges:
        nodes_out[r["from"]]["out_edge_ids"].append(r["id"]); nodes_out[r["to"]]["in_edge_ids"].append(r["id"])
    pois, unsnapped = mk_pois(proj, veh, dedges, nodes, ways, a.snap_max)
    restr, rseen, runres = mk_restrictions(rels, dedges, nodes, set(nodes_out))
    obstacles, ov_info = load_overlay(a.overlay, proj)
    chunks = build_chunks(dedges, nodes_out, pois, restr, obstacles, a.chunk, a.halo)
    # ---- write
    sizes = {}; rec_bytes = lambda x: len(json.dumps(x, separators=(",", ":")))
    edge_bytes = {r["id"]: rec_bytes(public(r)) for r in dedges}
    manifest_chunks = []; total_edge_records = 0; halo_edge_records = 0; bytes_edges_written = 0
    for (ix, iy), c in sorted(chunks.items()):
        cid = tid(ix, iy)
        doc = dict(schema=SCHEMA, chunk=dict(id=cid, ix=ix, iy=iy, size_m=a.chunk, bounds=[r2(v) for v in c["bounds"]], halo_m=a.halo, halo_bounds=[r2(v) for v in c["halo_bounds"]]),
                   owned_edge_ids=sorted(c["owned"]), halo_edge_ids=sorted(c["halo"]), owned_node_ids=sorted(c["owned_nodes"]),
                   edges=[public(r) for r in sorted((r for r in dedges if r["id"] in c["edges"]), key=lambda r: r["id"])],
                   nodes=[nodes_out[j] for j in sorted(c["nodes"])], restrictions=c["restr"], pois=c["pois"],
                   obstacles=[{k: v for k, v in o.items() if k != "_poly"} for o in c["obstacles"]])
        s = json.dumps(doc, separators=(",", ":")); fn = out/f"chunk_{cid}.json"; fn.write_text(s); sizes[cid] = len(s.encode())
        total_edge_records += len(c["edges"]); halo_edge_records += len(c["halo"]); bytes_edges_written += sum(edge_bytes[i] for i in c["edges"])
        manifest_chunks.append(dict(id=cid, file=fn.name, bytes=sizes[cid], owned_edges=len(c["owned"]), halo_edges=len(c["halo"]), nodes=len(c["nodes"]), owned_nodes=len(c["owned_nodes"]),
                                    pois=len(c["pois"]), restrictions=len(c["restr"]), obstacles=len(c["obstacles"])))
    (out/"restrictions_all.json").write_text(json.dumps(dict(schema=SCHEMA, note="every OSM restriction relation in the cache; chunk files carry only the resolved ones", restrictions=restr), indent=1))
    (out/"overlay_obstacles.json").write_text(json.dumps(dict(version=1, obstacles=[{k: v for k, v in o.items() if k != "_poly"} for o in obstacles], info=ov_info), indent=1))
    uniq = len(dedges); bytes_unique = sum(edge_bytes.values()); sizes_tot = sum(sizes.values())
    ctl_counts = collections.Counter(n["control"] for n in nodes_out.values())
    ctl_junc = collections.Counter(n["control"] for n in nodes_out.values() if n["kind"] == "junction")
    kind_counts = collections.Counter(n["kind"] for n in nodes_out.values())
    poi_counts = collections.Counter(p["type"] for p in pois); poi_q = collections.Counter(p["snap_quality"] for p in pois)
    raw_counts = dict(give_way_nodes=sum(1 for t in tagmap.values() if t.get("highway") == "give_way"), stop_nodes=sum(1 for t in tagmap.values() if t.get("highway") == "stop"),
                      traffic_signals_nodes=sum(1 for t in tagmap.values() if t.get("highway") == "traffic_signals"),
                      traffic_calming_nodes=sum(1 for t in tagmap.values() if "traffic_calming" in t), traffic_calming_ways=sum(1 for w in ways.values() if "traffic_calming" in (w.get("tags") or {})),
                      restriction_relations=sum(1 for r in rels.values() if (r.get("tags") or {}).get("type", "").startswith("restriction")),
                      mini_roundabout_nodes=sum(1 for t in tagmap.values() if t.get("highway") == "mini_roundabout"),
                      level_crossing_nodes=sum(1 for t in tagmap.values() if t.get("railway") == "level_crossing"),
                      median_barrier_ways=sum(1 for w in ways.values() if (w.get("tags") or {}).get("barrier") in ("median", "guard_rail", "jersey_barrier")),
                      area_highway_ways=sum(1 for w in ways.values() if "area:highway" in (w.get("tags") or {})))
    fetch_log = {}
    fl = pathlib.Path(a.osm).with_name("fetch_log_v2.json")
    if fl.exists():
        j = json.loads(fl.read_text()); fetch_log = dict(result=j.get("result", "OK"), attempts=len(j["attempts"]), failed_attempts=[x for x in j["attempts"] if not x.get("valid")])
    rb = lht_roundabout_check(ways, nodes, proj)
    stats = dict(
        edges_directed=len(dedges), edges_undirected=len(veh), edges_two_way_pairs=sum(1 for r in dedges if r["pair_id"] and r["dir"] == min(r["dir"], 1 - r["dir"]) and r["dir"] == 0) if False else sum(1 for r in dedges if r["pair_id"]) // 2,
        edges_one_way=sum(1 for r in dedges if r["one_way"]), edges_by_class=dict(collections.Counter(r["class"] for r in dedges)),
        edges_alley=sum(1 for r in dedges if r["is_alley"]), alley_by_src=dict(collections.Counter(r["alley_src"] for r in dedges if r["is_alley"])),
        alley_if_width_le_6m_for_reference=sum(1 for r in dedges if r["class"] in ("local", "service", "alley") and r["widthL"] + r["widthR"] <= 6.0),
        width_src=dict(collections.Counter(r["widthL_src"] for r in dedges)), edges_with_clearance=sum(1 for r in dedges if r["clearance_m"] is not None),
        edges_clearance_review=sum(1 for r in dedges if r["clearance_review"]), edges_slope_gt8pct=sum(1 for r in dedges if abs(r["slope_pct"]) > 8),
        centerline_vertex_spacing_m=dict(max=r2(max(spacing)), median=r2(float(np.median(spacing))), pct_segments_gt_5m=round(100 * sum(1 for s_ in spacing if s_ > 5) / len(spacing), 1)),
        nodes=len(nodes_out), nodes_by_kind=dict(kind_counts), nodes_by_control=dict(ctl_counts), junctions_by_control=dict(ctl_junc), junction_polygons=sum(1 for n in nodes_out.values() if n["polygon"]),
        police_nodes=ctl_counts.get("police", 0), signals_manned=sum(1 for n in nodes_out.values() if n["signal_manned"]),
        osm_feature_counts_in_v2_cache=raw_counts, restrictions=dict(by_type=rseen, total=len(restr), resolved=sum(1 for r in restr if r["resolved"]), unresolved=runres),
        pois=dict(snapped=len(pois), by_type=dict(poi_counts), snap_quality=dict(poi_q), unsnapped_by_type=unsnapped),
        obstacles=ov_info, edge_overrides=dict(ovr_info, applied_directed_edges=sum(1 for r in dedges if r["width_override"])), chunks=len(chunks),
        halo=dict(halo_m=a.halo, chunk_m=a.chunk, unique_edges=uniq, edge_records_written=total_edge_records, halo_edge_records=halo_edge_records,
                  record_duplication_factor=round(total_edge_records / uniq, 3), halo_share_of_records_pct=round(100 * halo_edge_records / total_edge_records, 1),
                  edge_json_bytes_unique=bytes_unique, edge_json_bytes_written=bytes_edges_written, edge_bytes_overhead_pct=round(100 * (bytes_edges_written / bytes_unique - 1), 1),
                  chunk_files_bytes=sizes_tot),
        roundabout_travel_vs_lht=rb, runtime_s=round(time.time() - T0, 2),
        pipeline_graph_crosscheck_v1_stats=dict(note="build_graph run on the v2 cache with stop/give_way splits", all_edges=len(edges), graph_nodes=len(gnodes)))
    manifest = dict(schema=SCHEMA, drivingSide="left", crs=a.crs, origin_xy=list(proj.origin), origin_lonlat=list(proj.origin_lonlat), axes="x=east,y=north,z=up, metres (local = projected - origin)",
                    chunk_size_m=a.chunk, chunk_indexing="ix=floor(x/size), iy=floor(y/size); id=f'{ix:+d}_{iy:+d}'; chunk owns edges by midpoint, nodes by position",
                    halo_m=a.halo, halo_rule="chunk file contains every directed edge intersecting the chunk box buffered by halo_m (whole edges, never clipped, same id in every chunk), plus every junction whose polygon intersects that box (with all incident edges), plus those nodes' neighbours referenced by from/to",
                    id_packing=dict(edge="(osm_way_id<<20)|(seg_pos<<1)|dir", seg_pos="0-based index of the lower-index end node of the segment in the ORIGINAL OSM way node list (<2^19)", dir="0 along OSM node order, 1 against", junction="OSM node id", json_safe="edge ids < 2^53 while osm_way_id < 2^33"),
                    control_enum=CONTROL_ENUM, control_enum_note="police is never produced from OSM; it comes only from a hand-authored overlay (not implemented in v1 data)",
                    width_semantics="widthL/widthR = usable carriageway width (kerb to kerb) to the left/right of the centreline in the directed edge's travel direction; constant per edge; *_src says where it came from; width_override is null unless hand-authored",
                    alley=dict(rule=f"class in (local,service,alley) and total width <= {a.alley_max_width} m, or service=alley tag", alley_src_values=["heuristic", "osm_tag"]),
                    targetSpeed="omitted by agreement", osm=dict(snapshot=d.get("osm3s", {}).get("timestamp_osm_base"), cache=str(pathlib.Path(a.osm).name), fetch=fetch_log),
                    attribution="Contains data from OpenStreetMap contributors, ODbL 1.0", counts=dict(edges_directed=len(dedges), nodes=len(nodes_out), pois=len(pois), restrictions_resolved=sum(1 for r in restr if r["resolved"]), restrictions_total=len(restr), chunks=len(chunks)),
                    chunks=manifest_chunks, stats_file="road_graph_stats.json")
    (out/"graph_manifest.json").write_text(json.dumps(manifest, indent=1)); (out/"road_graph_stats.json").write_text(json.dumps(stats, indent=1, default=str))
    # an excerpt of one real chunk for the docs
    best = max(manifest_chunks, key=lambda m: m["pois"] + m["restrictions"] + m["owned_edges"]); cdoc = json.loads((out/best["file"]).read_text())
    ex = dict(cdoc); keep = cdoc["owned_edge_ids"][:2] + cdoc["halo_edge_ids"][:1]; ex["edges"] = [e for e in cdoc["edges"] if e["id"] in keep]
    for e in ex["edges"]: e["centerline"] = e["centerline"][:3] + ([["..."]] if len(e["centerline"]) > 3 else [])
    nn = {x for e in ex["edges"] for x in (e["from"], e["to"])}; ex["nodes"] = [n for n in cdoc["nodes"] if n["id"] in nn][:2]
    for n in ex["nodes"]:
        if n["polygon"]: n["polygon"] = n["polygon"][:4] + [["..."]]
    ex["owned_edge_ids"] = [i for i in cdoc["owned_edge_ids"] if i in keep]; ex["halo_edge_ids"] = [i for i in cdoc["halo_edge_ids"] if i in keep]
    ex["owned_node_ids"] = [i for i in cdoc["owned_node_ids"] if i in nn]
    ex["pois"] = [p for p in cdoc["pois"] if p["edge"] in keep][:2]; ex["restrictions"] = cdoc["restrictions"][:1]; ex["obstacles"] = cdoc["obstacles"][:1]
    ex["_excerpt_note"] = f"abridged from chunk_{best['id']}.json: lists truncated, centerline/polygon truncated with '...'"
    (out/"chunk_example_excerpt.json").write_text(json.dumps(ex, indent=1))
    print(json.dumps(stats, indent=1, default=str))

if __name__ == "__main__": main()
