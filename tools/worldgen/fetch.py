"""Stage 1: fetch OSM via Overpass for a bbox, cache raw JSON."""
import json, sys, time, pathlib, requests
CACHE = pathlib.Path(__file__).resolve().parents[2]/"out/cache"; CACHE.mkdir(parents=True, exist_ok=True)
BBOX = (23.806, 90.366, 23.812, 90.374)  # S,W,N,E  (Mirpur 10 core)
ENDPOINTS = ["https://overpass-api.de/api/interpreter",
             "https://overpass.kumi.systems/api/interpreter",
             "https://overpass.private.coffee/api/interpreter"]
UA = {"User-Agent": "DhakaOpenWorld-worldgen/0.1 (ssakib04 github)"}
EXT_CLAUSES = """
 rel[type=restriction]{bb};
 node[highway~\"give_way|mini_roundabout|speed_camera\"]{bb};
 node[traffic_calming]{bb};
 way[traffic_calming]{bb};
 node[railway=level_crossing]{bb};
 node[public_transport~\"stop_position|platform\"]{bb};
 node[amenity~\"^(fuel|taxi|bus_station|parking|marketplace)$\"]{bb};
 way[amenity~\"^(fuel|taxi|bus_station|parking|marketplace)$\"]{bb};
 way[barrier~\"median|guard_rail|jersey_barrier\"]{bb};
 way[\"area:highway\"]{bb};
"""
def query(b, extended=False):
    s,w,n,e = b; bb = f"({s},{w},{n},{e})"
    ext = EXT_CLAUSES.format(bb=bb) if extended else ""
    return f"""[out:json][timeout:90];
(
 way[highway]{bb};
 way[building]{bb};
 way[\"building:part\"]{bb};
 rel[building]{bb};
 way[landuse]{bb};
 way[natural]{bb};
 way[leisure]{bb};
 way[waterway]{bb};
 way[barrier]{bb};
 way[railway]{bb};
 node[highway~\"traffic_signals|crossing|bus_stop|stop|street_lamp\"]{bb};
 node[barrier]{bb};
 node[ele]{bb};{ext}
);
out body; >; out skel qt;"""
def valid_overpass(content):
    """200 + JSON object + 'elements' list + no runtime-error remark (mirrors sometimes return 200 with a broken backend)."""
    try: d = json.loads(content)
    except Exception as ex: return False, "not json: "+repr(ex)[:80]
    if not isinstance(d, dict) or not isinstance(d.get("elements"), list): return False, "no elements list"
    if d.get("remark"): return False, "remark: "+str(d["remark"])[:160]
    return True, d.get("osm3s", {}).get("timestamp_osm_base")
def fetch(b=BBOX, out=None, extended=False, rounds=3):
    """extended=True: base query + restrictions, give_way, traffic_calming, extra POIs -> out/cache/raw_overpass_v2.json (the v1 cache is never overwritten)."""
    sfx = "_v2" if extended else ""
    out = pathlib.Path(out or CACHE/f"raw_overpass{sfx}.json"); log = []
    q = query(b, extended)
    pathlib.Path(CACHE/f"overpass_query{sfx}.ql").write_text(q)
    for ep in ENDPOINTS*rounds:   # public mirrors are flaky (502 / load-balanced to broken backend): retry round-robin
        time.sleep(2); t=time.time()
        try:
            r = requests.post(ep, data={"data": q}, headers=UA, timeout=120)
            log.append(dict(endpoint=ep, status=r.status_code, secs=round(time.time()-t,1), bytes=len(r.content)))
            ok, info = valid_overpass(r.content) if r.status_code==200 else (False, f"http {r.status_code}")
            log[-1]["valid"] = ok; log[-1]["info"] = info
            if ok:
                out.write_bytes(r.content)
                pathlib.Path(CACHE/f"fetch_log{sfx}.json").write_text(json.dumps(dict(bbox=b, extended=extended, osm_base=info, attempts=log), indent=1))
                print("OK", ep, len(r.content)); return out
        except Exception as ex:
            log.append(dict(endpoint=ep, error=repr(ex)[:200], secs=round(time.time()-t,1)))
        print("FAIL", log[-1])
    pathlib.Path(CACHE/f"fetch_log{sfx}.json").write_text(json.dumps(dict(bbox=b, extended=extended, attempts=log, result="ALL FAILED"), indent=1))
    sys.exit("all endpoints failed")
if __name__=="__main__": fetch(extended="--extended" in sys.argv)
