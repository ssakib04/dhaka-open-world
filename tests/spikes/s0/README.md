# S-0 spike

Throwaway Godot 4.7 project used by QA. Not `game/project.godot`.

- Play or open `scenes/s0_placeholder.tscn` for the 500 m stand-in (600 MultiMesh boxes, terrain, road, one directional light, 400 statistical pedestrians, 60 animated bodies, 30 kinematic vehicles, one 256 m tile load/unload).
- `scenes/stub_perf.tscn` is the named stub. Results from it are synthetic.
- `scenes/smoke.tscn` prints `S0_SMOKE_OK` and quits. CI uses it. It does not measure frames.
- Forward+ is set in `project.godot`. The driver is whatever the machine starts. That has not been recorded on the M2 Air.

Owner command (15 minute window, writes JSON, does not by itself pass S-0):

```bash
tools/qa/perf_run/run_s0_macos.sh
```

Criterion status is in `docs/qa/s0-spike-plan.md`. Every row is **not run**.
