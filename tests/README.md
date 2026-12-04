# Tests

The QA & Performance Engineer owns this directory.

`tests/qa/` is the pytest suite for `tools/qa/perf_run` (schema, parser, proposed budget, spike manifest). It does not launch Godot. T1 runs it.

`tests/spikes/s0/` is the throwaway Godot 4.7 spike (`project.godot`). It is not the game. The game project will be `game/project.godot` and is not here.

`tests/engine_free/placeholder_test.c` is the MSVC compile check until engine-free `libs/` exist.

Godot 4.7.x is accepted by the owner only pending spike S-0. See `docs/qa/S0-SPIKE-PLAN.md`.
