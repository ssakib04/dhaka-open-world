"""Independent read-back checks of out/road_graph/ (does not import the exporter).
Run: python tools/worldgen/verify_road_graph.py [--dir out/road_graph]   -> exit code 1 and FAIL lines if any check fails.
Checks: schema fields/types, unique ids, id packing round-trip, boundary-crossing edge ids + records identical across chunks,
halo completeness (recomputed from geometry), junction polygons complete in every chunk they touch, reference integrity, manifest counts."""
import argparse, collections, glob, json, math, pathlib, sys
from shapely.geometry import LineString, Point, Polygon, box
ap = argparse.ArgumentParser(); ap.add_argument("--dir", default=str(pathlib.Path(__file__).resolve().parents[2]/"out/road_graph")); a = ap.parse_args()
root = pathlib.Path(a.dir); fails = []; res = {}
def chk(name, ok, detail=""):
    res[name] = dict(ok=bool(ok), detail=detail)
    if not ok: fails.append(f"{name}: {detail}")
man = json.loads((root/"graph_manifest.json").read_text())
H = man["halo_m"]; C = man["chunk_size_m"]
chunks = {}
for f in sorted(glob.glob(str(root/"chunk_*.json"))):
    if f.endswith("chunk_example_excerpt.json"): continue
    d = json.loads(pathlib.Path(f).read_text()); chunks[d["chunk"]["id"]] = d
chk("chunk_files_match_manifest", set(chunks) == {c["id"] for c in man["chunks"]}, f"files={len(chunks)} manifest={len(man['chunks'])}")
CTL = set(man["control_enum"]); CLASSES = {"motorway", "arterial", "collector", "local", "service", "alley"}
EDGE_F = ["id", "osm_way_id", "seg_pos", "dir", "from", "to", "pair_id", "class", "osm_highway", "one_way", "length_m", "centerline", "widthL", "widthR", "widthL_src", "widthR_src",
          "width_override", "nominal_lanes", "lanes_src", "speed_limit_kph", "speed_src", "surface", "osm_surface", "surface_src", "slope_pct", "footpath_l_m", "footpath_r_m", "is_alley", "alley_src",
          "is_link", "is_roundabout", "is_bridge", "is_tunnel", "osm_layer", "clearance_m", "clearance_src", "clearance_review", "clearance_verified"]
NODE_F = ["id", "x", "y", "z", "kind", "vehicle_degree", "control", "control_src", "polygon", "signal_approaches", "in_edge_ids", "out_edge_ids", "clip_edge"]
POI_F = ["osm_id", "osm_type", "type", "subtype", "edge", "edge_opposite", "s_m", "side", "offset_m", "snap_quality"]
RES_F = ["osm_relation_id", "restriction", "from_edge", "to_edge", "via_node", "resolved", "conflicts_with_oneway"]
CH_F = ["schema", "schema_version", "chunk", "owned_edge_ids", "halo_edge_ids", "owned_node_ids", "edges", "nodes", "restrictions", "pois", "obstacles"]
miss = collections.Counter(); badtype = collections.Counter()
canon = lambda o: json.dumps(o, sort_keys=True, separators=(",", ":"))
E = {}; Ecanon = {}; N = {}; Ncanon = {}; inconsistent = []
for cid, d in chunks.items():
    for k in CH_F:
        if k not in d: miss[f"chunk.{k}"] += 1
    for e in d["edges"]:
        for k in EDGE_F:
            if k not in e: miss[f"edge.{k}"] += 1
        if not isinstance(e["id"], int) or isinstance(e["id"], bool): badtype["edge.id"] += 1
        if e["class"] not in CLASSES: badtype["edge.class"] += 1
        if e["is_alley"] and e["alley_src"] not in ("osm_tag", "osm_width", "authored"): badtype["edge.alley_src"] += 1
        if e["is_alley"] and e["widthL_src"] == "class_default" and e["alley_src"] not in ("osm_tag", "authored"): badtype["edge.alley_from_class_default_width"] += 1
        if e["clearance_m"] is None and e["clearance_verified"] is not None: badtype["edge.clearance_verified_without_value"] += 1
        if e["clearance_verified"] is True and e["clearance_src"] == "osm_maxheight" and e["clearance_review"]: badtype["edge.clearance_verified_but_review"] += 1
        if "targetSpeed" in e or "target_speed" in e: badtype["edge.targetSpeed_present"] += 1
        c = canon(e)
        if e["id"] in E and Ecanon[e["id"]] != c: inconsistent.append(("edge", e["id"], cid))
        E.setdefault(e["id"], e); Ecanon.setdefault(e["id"], c)
    for n in d["nodes"]:
        for k in NODE_F:
            if k not in n: miss[f"node.{k}"] += 1
        if n["control"] not in CTL: badtype["node.control"] += 1
        c = canon(n)
        if n["id"] in N and Ncanon[n["id"]] != c: inconsistent.append(("node", n["id"], cid))
        N.setdefault(n["id"], n); Ncanon.setdefault(n["id"], c)
    for p in d["pois"]:
        for k in POI_F:
            if k not in p: miss[f"poi.{k}"] += 1
    for r in d["restrictions"]:
        for k in RES_F:
            if k not in r: miss[f"restriction.{k}"] += 1
chk("schema_fields_present", not miss, dict(miss)); chk("schema_types_and_enums_ok", not badtype, dict(badtype))
chk("manifest_declares_drivingSide_left", man.get("drivingSide") == "left"); chk("no_police_control_from_osm", all(n["control"] != "police" for n in N.values()))
chk("manifest_control_enum", man["control_enum"] == ["uncontrolled", "give_way", "stop", "signal", "police", "roundabout"])
sv = man.get("schema_version"); chk("manifest_has_schema_version", isinstance(sv, str) and len(sv) > 0, sv)
chk("every_chunk_schema_version_matches_manifest", all(d.get("schema_version")==sv and d.get("schema")==man.get("schema") for d in chunks.values()),
    f"manifest schema={man.get('schema')} version={sv}")

# --- unique ids
dupe_in_chunk = [(cid, k) for cid, d in chunks.items() for k, v in collections.Counter(e["id"] for e in d["edges"]).items() if v > 1]
dupe_n_in_chunk = [(cid, k) for cid, d in chunks.items() for k, v in collections.Counter(n["id"] for n in d["nodes"]).items() if v > 1]
chk("edge_ids_unique_within_each_chunk", not dupe_in_chunk, dupe_in_chunk[:3]); chk("node_ids_unique_within_each_chunk", not dupe_n_in_chunk, dupe_n_in_chunk[:3])
chk("same_id_same_record_across_chunks", not inconsistent, inconsistent[:5])
owners = collections.Counter(i for d in chunks.values() for i in d["owned_edge_ids"])
chk("every_edge_owned_by_exactly_one_chunk", set(owners) == set(E) and all(v == 1 for v in owners.values()), f"unique_edges={len(E)} owned_ids={len(owners)} multi_owned={sum(1 for v in owners.values() if v>1)}")
nown = collections.Counter(i for d in chunks.values() for i in d["owned_node_ids"])
chk("every_node_owned_by_exactly_one_chunk", set(nown) == set(N) and all(v == 1 for v in nown.values()), f"unique_nodes={len(N)} owned={len(nown)}")
# --- id packing round trip and pairing
bad_pack = [i for i, e in E.items() if (i >> 20, (i >> 1) & 0x7FFFF, i & 1) != (e["osm_way_id"], e["seg_pos"], e["dir"]) or i >= 2**53]
chk("id_packing_roundtrip_and_json_safe", not bad_pack, bad_pack[:3])
bad_pair = [i for i, e in E.items() if (e["pair_id"] is not None) and (e["pair_id"] not in E or E[e["pair_id"]]["pair_id"] != i or E[e["pair_id"]]["from"] != e["to"] or E[e["pair_id"]]["to"] != e["from"])]
chk("pair_ids_symmetric_and_reversed", not bad_pair, bad_pair[:3])
bad_ow = [i for i, e in E.items() if e["one_way"] == (e["pair_id"] is not None)]
chk("oneway_iff_no_pair", not bad_ow, bad_ow[:3])
zero = [i for i, e in E.items() if e["length_m"] <= 0 or len(e["centerline"]) < 2 or any(len(p) != 3 for p in e["centerline"])]
chk("no_zero_length_edges_and_3d_centerlines", not zero, zero[:3])
chk("edge_endpoints_match_centerline_nodes", all(abs(E[i]["centerline"][0][0] - N[E[i]["from"]]["x"]) < 0.02 and abs(E[i]["centerline"][0][1] - N[E[i]["from"]]["y"]) < 0.02 and
    abs(E[i]["centerline"][-1][0] - N[E[i]["to"]]["x"]) < 0.02 and abs(E[i]["centerline"][-1][1] - N[E[i]["to"]]["y"]) < 0.02 for i in E), "centerline start/end vs from/to node xy within 2 cm")
# --- halo + boundary crossing, recomputed from geometry (independent of the exporter's own lists)
geom = {i: LineString([(p[0], p[1]) for p in e["centerline"]]) for i, e in E.items()}
bad_halo, bad_cross, crossing_edges, n_cross_pairs = [], [], 0, 0
for cid, d in chunks.items():
    cb = d["chunk"]["bounds"]; hb = box(cb[0] - H, cb[1] - H, cb[2] + H, cb[3] + H); cbox = box(*cb)
    present = {e["id"] for e in d["edges"]}
    for i, g in geom.items():
        if g.intersects(hb) and i not in present: bad_halo.append((cid, i))
        if g.intersects(cbox) and i not in present: bad_cross.append((cid, i))
chk("halo_complete_every_edge_within_halo_present", not bad_halo, f"missing={len(bad_halo)} e.g. {bad_halo[:3]}")
chk("boundary_crossing_edges_present_in_every_chunk_they_touch", not bad_cross, f"missing={len(bad_cross)} e.g. {bad_cross[:3]}")
for i, g in geom.items():
    touched = [cid for cid, d in chunks.items() if g.intersects(box(*d["chunk"]["bounds"]))]
    if len(touched) > 1:
        crossing_edges += 1
        n_cross_pairs += 1 if all(i in {e["id"] for e in chunks[c]["edges"]} for c in touched) else 0
res["boundary_crossing_edges"] = dict(count=crossing_edges, present_in_all_touched_chunks=n_cross_pairs)
chk("boundary_crossing_edges_counted_and_all_present", crossing_edges > 0 and n_cross_pairs == crossing_edges, f"{n_cross_pairs}/{crossing_edges}")
# ownership by midpoint recomputed
bad_own = []
for cid, d in chunks.items():
    for i in d["owned_edge_ids"]:
        m = geom[i].interpolate(0.5, normalized=True)
        if (math.floor(m.x / C), math.floor(m.y / C)) != (d["chunk"]["ix"], d["chunk"]["iy"]): bad_own.append((cid, i))
chk("owned_edges_midpoint_inside_owner_chunk", not bad_own, bad_own[:3])
# --- junction polygons complete in every chunk they touch
npoly = {i: Polygon(n["polygon"]) for i, n in N.items() if n["polygon"]}
bad_poly_valid = [i for i, p in npoly.items() if not p.is_valid or p.area < 1.0 or not p.buffer(0.05).contains(Point(N[i]["x"], N[i]["y"]))]
chk("junction_polygons_valid_and_contain_node", not bad_poly_valid, bad_poly_valid[:3])
bad_jt, bad_inc, touch_pairs = [], [], 0
for cid, d in chunks.items():
    cbox = box(*d["chunk"]["bounds"]); ids_n = {n["id"]: n for n in d["nodes"]}; ids_e = {e["id"] for e in d["edges"]}
    for j, p in npoly.items():
        if p.intersects(cbox):
            touch_pairs += 1
            if j not in ids_n: bad_jt.append((cid, j)); continue
            if canon(ids_n[j]["polygon"]) != canon(N[j]["polygon"]): bad_jt.append((cid, j, "polygon differs"))
            if any(i not in ids_e for i in N[j]["in_edge_ids"] + N[j]["out_edge_ids"]): bad_inc.append((cid, j))
chk("junction_polygon_present_complete_in_every_chunk_it_touches", not bad_jt, f"touch pairs={touch_pairs} bad={bad_jt[:3]}")
chk("junction_incident_edges_all_present_in_those_chunks", not bad_inc, bad_inc[:3])
multi = sum(1 for j, p in npoly.items() if sum(1 for d in chunks.values() if p.intersects(box(*d["chunk"]["bounds"]))) > 1)
res["junction_polygons_touching_more_than_one_chunk"] = multi
chk("some_junction_polygon_straddles_a_chunk_boundary_so_the_test_is_not_vacuous", multi > 0, f"count={multi}")
# --- reference integrity
bad_ref = []
for cid, d in chunks.items():
    ids_n = {n["id"] for n in d["nodes"]}; ids_e = {e["id"] for e in d["edges"]}
    for e in d["edges"]:
        if e["from"] not in ids_n or e["to"] not in ids_n: bad_ref.append((cid, "edge_node", e["id"]))
        if e["pair_id"] is not None and e["pair_id"] not in ids_e: bad_ref.append((cid, "pair", e["id"]))
    for p in d["pois"]:
        if p["edge"] not in ids_e: bad_ref.append((cid, "poi_edge", p["osm_id"]))
        elif not (0 <= p["s_m"] <= E[p["edge"]]["length_m"] + 0.05): bad_ref.append((cid, "poi_s", p["osm_id"]))
    for r in d["restrictions"]:
        if r["resolved"] and (r["from_edge"] not in ids_e or r["to_edge"] not in ids_e or r["via_node"] not in ids_n): bad_ref.append((cid, "restriction", r["osm_relation_id"]))
        if r["resolved"] and E[r["from_edge"]]["to"] != r["via_node"] or r["resolved"] and E[r["to_edge"]]["from"] != r["via_node"]: bad_ref.append((cid, "restriction_via_geometry", r["osm_relation_id"]))
    for n in d["nodes"]:
        if any(i not in E for i in n["in_edge_ids"] + n["out_edge_ids"]): bad_ref.append((cid, "node_edge_unknown", n["id"]))
chk("reference_integrity_edges_nodes_pois_restrictions", not bad_ref, bad_ref[:5])
# --- manifest counts
mc = man["counts"]
chk("manifest_counts_match_files", mc["edges_directed"] == len(E) and mc["nodes"] == len(N) and mc["chunks"] == len(chunks), f"manifest={mc} files edges={len(E)} nodes={len(N)}")
pois_u = {(p["osm_type"], p["osm_id"], p["type"]) for d in chunks.values() for p in d["pois"]}
chk("pois_unique_snapped_equals_manifest", len(pois_u) == mc["pois"], f"{len(pois_u)} vs {mc['pois']}")
rs_u = {r["osm_relation_id"] for d in chunks.values() for r in d["restrictions"]}
rs_res = {r["osm_relation_id"] for d in chunks.values() for r in d["restrictions"] if r.get("resolved")}
rs_conf = [r for d in chunks.values() for r in d["restrictions"] if r.get("conflicts_with_oneway")]
# unique by id
seen_c=set(); conf_unique=[]
for r in rs_conf:
    if r["osm_relation_id"] in seen_c: continue
    seen_c.add(r["osm_relation_id"]); conf_unique.append(r)
chk("resolved_restrictions_in_chunks_match_manifest", len(rs_res) == mc.get("restrictions_resolved", 0), f"{len(rs_res)} vs {mc.get('restrictions_resolved')}")
applied = [r for d in chunks.values() for r in d["restrictions"] if r.get("conflicts_with_oneway") and r.get("resolved")]
chk("conflicts_with_oneway_are_not_applied", not applied, applied[:3])
# list conflicts from restrictions_all.json (authoritative complete list) for a human check
allp = root/"restrictions_all.json"
all_conf=[]
if allp.exists():
    all_conf=[r for r in json.loads(allp.read_text())["restrictions"] if r.get("conflicts_with_oneway")]
    chk("restrictions_all_conflicts_count_matches_manifest", len(all_conf)==mc.get("restrictions_conflicts_with_oneway", len(all_conf)), f"{len(all_conf)} vs {mc.get('restrictions_conflicts_with_oneway')}")
else:
    chk("restrictions_all_json_present", False, "missing restrictions_all.json")
res["restrictions_conflicts_with_oneway"] = [dict(osm_relation_id=r["osm_relation_id"], restriction=r.get("restriction"), from_way=r.get("from_way"), to_way=r.get("to_way"), via_node=r.get("via_node"), unresolved_reason=r.get("unresolved_reason")) for r in all_conf]

# --- overhead recomputed from files
recs = sum(len(d["edges"]) for d in chunks.values()); halo = sum(len(d["halo_edge_ids"]) for d in chunks.values())
res["halo_overhead_from_files"] = dict(chunks=len(chunks), unique_edges=len(E), edge_records=recs, halo_records=halo, duplication_factor=round(recs / len(E), 3),
                                      chunk_files_bytes=sum(pathlib.Path(f).stat().st_size for f in glob.glob(str(root/"chunk_*.json")) if not f.endswith("excerpt.json")))
res["counts_from_files"] = dict(edges_directed=len(E), nodes=len(N), junctions_by_control=dict(collections.Counter(n["control"] for n in N.values() if n["kind"] == "junction")),
                               nodes_by_control=dict(collections.Counter(n["control"] for n in N.values())), pois=len(pois_u), restrictions_resolved=len(rs_res), restrictions_conflicts_with_oneway=len(conf_unique), restrictions_in_chunks=len(rs_u))

# --- v1.1 signal / alley / clearance / halo-size rules
# mid-edge (kind != junction) nodes must not themselves carry control=signal
mid_sig = [n["id"] for n in N.values() if n["kind"] != "junction" and n["control"]=="signal"]
chk("no_mid_edge_node_has_control_signal", not mid_sig, mid_sig[:5])
# inferred attachments: one junction only, dist <= 25 m, approach edge heads into the junction
ATTACH_M = 25.0
used_signals=collections.Counter(); bad_att=[]
for n in N.values():
    if n["control_src"]=="inferred_from_signal_node":
        if n["control"]!="signal": bad_att.append((n["id"], "control_not_signal"))
        if n["kind"]!="junction": bad_att.append((n["id"], "not_a_junction"))
        if not n.get("signal_approaches"): bad_att.append((n["id"], "no_approaches"))
        for a in n.get("signal_approaches") or []:
            used_signals[a["osm_node_id"]] += 1
            if a["dist_m"] > ATTACH_M + 0.05: bad_att.append((n["id"], "dist_gt_25", a))
            inc = a.get("incoming_edge")
            if inc not in E or E[inc]["to"] != n["id"]: bad_att.append((n["id"], "incoming_edge_does_not_head_into_junction", a))
            se = a.get("signal_edge")
            if se not in E: bad_att.append((n["id"], "missing_signal_edge", a))
chk("inferred_signal_attachments_one_junction_within_25m_inbound", not bad_att and all(v==1 for v in used_signals.values()), {"bad": bad_att[:5], "signals_used_more_than_once": [i for i,v in used_signals.items() if v>1]})
# unattached signals are edge features (type=signal) and are not also attached
sig_pois={(p["osm_type"], p["osm_id"]) for p in (x for d in chunks.values() for x in d["pois"]) if p["type"]=="signal"}
overlap=set(used_signals) & {i for _,i in sig_pois}
chk("unattached_signals_are_edge_features_not_also_attached", not overlap, list(overlap)[:5])
all_app=collections.Counter(a["osm_node_id"] for n in N.values() for a in (n.get("signal_approaches") or []))
chk("each_signal_node_attached_to_at_most_one_junction", all(v==1 for v in all_app.values()), {i:v for i,v in all_app.items() if v>1})

# alley honesty
bad_al=[(e["id"], e["alley_src"], e["widthL_src"], e["widthL"]+e["widthR"]) for e in E.values()
        if e["is_alley"] and e["alley_src"] not in ("osm_tag","osm_width","authored")]
bad_al += [(e["id"], "class_default_width") for e in E.values()
           if e["is_alley"] and e["widthL_src"]=="class_default" and e["alley_src"] not in ("osm_tag","authored")]
chk("alley_never_from_class_default_width_alone", not bad_al, bad_al[:5])
# unverified clearance: odd OSM maxheight must not be marked verified
bad_clr=[(e["id"], e["clearance_m"], e["clearance_src"], e["clearance_verified"]) for e in E.values()
         if e["clearance_src"]=="osm_maxheight" and e["clearance_m"] is not None
         and not (3.0 <= e["clearance_m"] <= 8.0) and e["clearance_verified"] is not False]
chk("odd_osm_maxheight_is_clearance_verified_false", not bad_clr, bad_clr[:5])
# halo size policy documented; warn list present; no chunk over 1 MB without a warning
warn_ids={w["id"] for w in man.get("chunk_size_warnings") or []}
limit=man.get("chunk_size_warn_bytes", 1_000_000)
over=[]
for cid in chunks:
    fp=root/f"chunk_{cid}.json"
    sz=fp.stat().st_size if fp.exists() else 0
    if sz>limit: over.append((cid, sz))
chk("chunk_size_warnings_cover_files_over_1MB", all(cid in warn_ids for cid,_ in over), {"over": over, "warned": list(warn_ids)})
chk("halo_clip_policy_documented_as_not_implemented", man.get("halo_clip",{}).get("implemented") is False, man.get("halo_clip"))

res["_summary"] = dict(checks=sum(1 for k, v in res.items() if isinstance(v, dict) and "ok" in v), failed=len(fails))
print(json.dumps(res, indent=1)); (root/"verify_road_graph.json").write_text(json.dumps(res, indent=1))
for f in fails: print("FAIL", f)
conf = res.get("restrictions_conflicts_with_oneway") or []
if conf:
    print("RESTRICTIONS CONFLICTING WITH ONEWAY (data only, not applied, for human check):")
    for r in conf:
        print(" ", json.dumps(r, ensure_ascii=False))
print("ALL CHECKS PASSED" if not fails else f"{len(fails)} CHECK(S) FAILED"); sys.exit(1 if fails else 0)
