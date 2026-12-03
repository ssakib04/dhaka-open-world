"""Stage 1: fetch OSM via Overpass for a bbox, cache raw JSON."""
import json, sys, time, pathlib, requests
CACHE = pathlib.Path(__file__).resolve().parents[2]/"out/cache"; CACHE.mkdir(parents=True, exist_ok=True)
BBOX = (23.806, 90.366, 23.812, 90.374)  # S,W,N,E  (Mirpur 10 core)
ENDPOINTS = ["https://overpass-api.de/api/interpreter",
             "https://overpass.kumi.systems/api/interpreter",
             "https://overpass.private.coffee/api/interpreter"]
UA = {"User-Agent": "DhakaOpenWorld-worldgen/0.1 (ssakib04 github)"}
def query(b):
    s,w,n,e = b; bb = f"({s},{w},{n},{e})"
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
 node[ele]{bb};
);
out body; >; out skel qt;"""
def fetch(b=BBOX, out=None):
    out = pathlib.Path(out or CACHE/"raw_overpass.json"); log = []
    q = query(b)
    pathlib.Path(CACHE/"overpass_query.ql").write_text(q)
    for ep in ENDPOINTS*3:   # public mirrors are flaky (502 / load-balanced to broken backend): retry round-robin
        time.sleep(2); t=time.time()
        try:
            r = requests.post(ep, data={"data": q}, headers=UA, timeout=120)
            log.append(dict(endpoint=ep, status=r.status_code, secs=round(time.time()-t,1), bytes=len(r.content)))
            if r.status_code==200 and r.content.lstrip().startswith(b"{"):
                out.write_bytes(r.content)
                pathlib.Path(CACHE/"fetch_log.json").write_text(json.dumps(dict(bbox=b, attempts=log), indent=1))
                print("OK", ep, len(r.content)); return out
        except Exception as ex:
            log.append(dict(endpoint=ep, error=repr(ex)[:200], secs=round(time.time()-t,1)))
        print("FAIL", log[-1])
    pathlib.Path(CACHE/"fetch_log.json").write_text(json.dumps(dict(bbox=b, attempts=log), indent=1))
    sys.exit("all endpoints failed")
if __name__=="__main__": fetch()
