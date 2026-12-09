# dow_traffic_logic

Engine-free loader for `dow-road-graph/1.1` manifests and chunks. `load_graph` takes `dt` and rejects `dt <= 0`. `step_followers` moves kinematic vehicles along a loaded centerline at the caller's step; traffic decisions use 0.05 s (20 Hz). A follower stops at the end of its edge. Restrictions with `conflicts_with_oneway` are stored and not applied. No platform-specific APIs.

The fixture under `tests/fixtures/` is a reduced copy of the abridged `chunk_+0_+0` excerpt in World Gen's feasibility note at commit `5a0d42d`. The generated `out/road_graph/` tree is not in git.
