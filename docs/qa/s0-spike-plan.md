# Spike S-0

Throwaway Godot project: `tests/spikes/s0/project.godot` (QA-owned). The real game will be `game/project.godot` (Gameplay-owned) and is not in the tree. CI skips that path with an explicit message while it is missing.

Engine line: Godot 4.7.x, CI pin 4.7.2-stable. ADR-001 on `feature/architecture` at `57b2845561c7407eaf3bafa578d3252897b9855e` is **Accepted-by-Owner, pending this spike**. It is not fully Accepted. Budgets in `config/perf/budgets.json` stay **proposed** until the spike is ratified.

The wording below is the gate from that ADR. Status stays **not run** until a real run produces evidence. Scaffolding is not evidence. A headless VM run is not evidence for C2–C5.

## Criteria

Quoted from ADR-001, "Gate — spike S-0":

1. `godot --headless --check-only/--import/--export-pack` and an engine-free unit-test suite run green on free GitHub **ubuntu-latest** and **macos-latest (arm64)** runners (workflow committed; link to run).
2. A placeholder 500 m × 500 m scene (≥ 600 box buildings via MultiMesh/instancing, one terrain/road mesh, directional light, baked or simple lighting) renders at **≥ 30 fps at 1280×720 internal** on the M2 Air after a **15-minute heat-soak** (throttled state), Metal driver, Forward+ or Mobile (record which).
3. 400 instanced pedestrians (statistical LOD) + 60 animated + 30 simulated vehicles: game-thread logic ≤ 8 ms measured on the same run.
4. Tile streaming: load/unload a 256 m tile (from the WorldTile contract) with no frame > 50 ms.
5. Editor stays responsive: editor RAM ≤ 3 GB for the scene above and total system memory pressure stays out of "red" with editor + browser + one agent tool open (**8 GB Mac, confirmed**).
6. Windows path (ADR-010): the same project exports for Windows on a free `windows-latest` runner and the headless smoke scene runs there (workflow committed; link to run).

## How each one is measured

| ID | How | Who | Status | Evidence |
| --- | --- | --- | --- | --- |
| C1 | T1 `pytest tests/qa` on `ubuntu-latest` and `macos-latest`, and T2 Godot `--check-only`, `--import`, smoke, `--export-pack` on those same two labels. Pass means the workflow runs for one commit are green and linked. | GitHub Actions, free runners | not run | none |
| C2 | `tools/qa/perf_run/run_s0_macos.sh` on the owner's MacBook Air M2. The JSON must have `synthetic: false`, `heat_soaked: true`, `rendering_driver` containing `metal`, internal 1280×720, Forward+ or Mobile recorded, and average frame time within the proposed 33.3 ms. The scene manifest asks for 600 MultiMesh boxes, a terrain plane, a road box, and one unshadowed directional light (simple lighting, not baked). | Owner, locally. CI cannot present Metal or heat-soak this laptop | not run | none |
| C3 | Same JSON as C2. The scene is the ADR minimum (at least 400 statistical, 60 animated, 30 vehicles). The proposed budget is a different number: 460 simulated pedestrians, at most 60 animated (`config/perf/budgets.json`). Measurement settings, set in the spike project: physics 60 Hz, `max_physics_steps_per_frame` 4, AI logic 20 Hz. `metrics.game_thread_ms` is the maximum per-frame time inside `step_logic`, which runs the stand-in AI only on the 20 Hz ticks. The proposed ceiling is 8 ms. CI smoke prints `C3_RATES_OK` when the settings match. That line is not this measurement. | Owner, same run as C2 | not run | none |
| C4 | Same run. The stand-in reads `res://data/tile_+0_+0.json` (tile id `+0_+0`, 256 m bounds), instances a plane, then frees it. `metrics.tile_load_frame_ms` is the following frame's delta and must be ≤ 50. This is not the World Generation module and not a streamed world. | Owner, same run as C2 | not run | none |
| C5 | Open `tests/spikes/s0/scenes/s0_placeholder.tscn` in the Godot editor on the 8 GB M2 Air. Do not press Play. With a browser and one agent tool also open, read the editor process in Activity Monitor and the memory-pressure color. Pass is editor RAM ≤ 3 GB and pressure not red. Manual. | Owner | not run | none |
| C6 | T5 on `windows-latest`: MSVC placeholder, Godot headless smoke (`S0_SMOKE_OK`), and `--export-release` "Windows Desktop". Pass means that run is green and linked. The exe artifact is `s0-windows-export`. | GitHub Actions, free `windows-latest` | not run | none |
| C7 automated | Smoke loads `tests/spikes/s0/fonts/NotoSansBengali-VF.ttf` (OFL, see `fonts/OFL.txt`) and resolves a glyph for ঢাকা. The smoke prints `C7_FONT_OK`. T2 runs this on `ubuntu-latest` and `macos-latest`. T5 runs it on `windows-latest`. Non-gating for ADR-001. A missing marker still fails the smoke so the check is real. | GitHub Actions on those three runner labels | not run | none |
| C7 manual | A person looks at ঢাকা in the soak window on the M2 Air and on a Windows machine. Empty boxes fail. The glyph check does not replace this. | Owner on the Mac; a Windows tester for the Windows look | not run | none |

The one-command Mac runner writes JSON under `tests/spikes/s0/build/`. Writing the file does not flip a row in this table. A reviewer updates a row only after reading the JSON or the Actions log.

## What the scaffold actually contains

- `scenes/s0_placeholder.tscn` builds the placeholder in script from `data/scene_manifest.json` so the editor and a Play run both construct the MultiMeshes. `@tool` builds them when the scene is opened.
- `scenes/stub_perf.tscn` is the named stub. `perf_run --stub` marks JSON synthetic even if Godot is not installed.
- `scenes/smoke.tscn` prints `S0_SMOKE_OK` and quits. It does not load the 500 m scene. CI smoke is not a frame-time measurement.
- Renderer in `project.godot` is Forward+. The driver (Metal, dummy, or something else) is recorded by a run. Nothing has recorded it on the M2 Air.
