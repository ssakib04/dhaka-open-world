# perf_run

Scripted benchmark wrapper for Dhaka Open World. It writes one JSON file with the host, the git SHA, the proposed budget in `config/perf/budgets.json`, and frame or memory fields. Every number in that budget is **proposed** until spike S-0 ratifies it. No measurement has been taken.

The engine line is Godot 4.7.x, pinned in CI at 4.7.2-stable, still pending S-0 (`ADR-001` on `feature/architecture` at `57b2845`).

## Results are synthetic unless a real windowed run says otherwise

`synthetic: true` means the JSON is **not** a performance result. The stub scene is always synthetic. A headless run is always synthetic. `heat_soaked` is true only for a non-synthetic run that lasted the proposed 15 minutes. It cannot be true on a synthetic result. A windowed Windows run can be heat-soaked without being a Metal capture; C2 on the Mac still requires the driver string to contain `metal`.

Do not quote `avg_frame_time_ms` from a synthetic file as an FPS claim.

## Commands

Stub, no Godot required (unit tests and machines with no engine):

```bash
python3 tools/qa/perf_run/perf_run.py --stub --out tests/spikes/s0/build/stub-perf.json
```

The named stub scene is `res://scenes/stub_perf.tscn` under `tests/spikes/s0/`. Passing `--stub --godot /path/to/Godot` launches that scene for one second and still marks the JSON synthetic.

S-0 spike on the owner's Mac (one command, windowed, heat-soak length from the budget):

```bash
tools/qa/perf_run/run_s0_macos.sh
```

Set `GODOT` if the editor is not in `/Applications`. A shorter dry run is not evidence:

```bash
python3 tools/qa/perf_run/perf_run.py --spike --godot "$GODOT" --seconds 5 --out /tmp/s0-dry.json
```

That file stays synthetic because five seconds is not the heat-soak.

Windows testers use the same Python entry point and attach the JSON with the issue form `.github/ISSUE_TEMPLATE/windows-tester-report.yml`. Three independent non-synthetic results are required before any claim of Windows support. See `docs/qa/windows-testers.md`.

## Schema

`schema/perf_result.schema.json` is JSON Schema draft 2020-12. `tests/qa/test_perf_run.py` validates stub output and the parser. Those tests do not launch Godot and do not measure a frame.
