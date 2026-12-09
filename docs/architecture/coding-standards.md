# Coding standards (Proposed, rev 2)
**C++ (`libs/`, `extensions/`):** C++20; `clang-format` + `clang-tidy` configs in repo root; namespace `dow::<module>`; no engine headers in `libs/`; `godot-cpp` only in `extensions/`; no raw `new/delete` in libs (`std::unique_ptr`/value types); no exceptions in libs (return `Result<T,Error>`); no global mutable state; public headers in `include/dow/`, internals in `src/`; every public function documented (what, units, thread-safety). Build with CMake; must compile on Linux x64 (GCC/Clang) **and** macOS arm64 (Apple Clang) in CI T1.
**GDScript (`game/`):** typed GDScript (`static typing` everywhere, warnings-as-errors for untyped), `gdlint`/`gdformat` style [third-party tools, free — verify at S-0]; one script per node responsibility; no game rules in scenes; scripts are glue over `libs/`/GDExtension APIs; `godot --headless --check-only` must pass in CI T2.
**Threading:** libs are thread-compatible; sim data in struct-of-arrays; hot loops must not allocate. State the threading model in each module README.
**Units:** metres, seconds, radians, kg in libs and data; conversion to engine axes only in `DowCoord`. Suffix names when ambiguous (`speed_mps`, `yaw_rad`).
**IDs:** 64-bit stable ids (`DowId`) never reused; strings only at tool boundaries.
**Python (`tools/`):** 3.11, type hints, `ruff` + `mypy --strict` for new code, `pytest`; CLI entry points with `--help`; deterministic outputs (sorted keys, fixed seeds); no network access except `tools/geo`.
**Data:** JSON Schema Draft 2020-12; every file has `schema_version`; canonical formatting (2-space, sorted keys) enforced in CI.
**Scenes/resources:** text `.tscn/.tres` only, small; prefer generated scenes; never hand-edit generated files; no binary assets without ADR-004 allow-list compliance.
**Free-only:** no paid tools, assets or services in any script or workflow; record every third-party asset/library licence in `ASSET_SOURCES_AND_LICENSES.md`.
**Tests:** every PR adds/updates tests; engine-free unit tests (Catch2/GoogleTest, pytest) for libs; headless Godot smoke tests for modules; contract tests for each public API; perf tests in `tests/perf` with budgets in `config/perf`, run locally (T3), results as small committed JSON.
**Commits/PRs:** Conventional Commits (`feat(world): …`); PR template: summary, contract impact, tests run (command + result), perf impact (heat-soaked numbers if relevant). Never claim a test passed without CI/log evidence.
**Logging:** `[dow.<module>]` prefix; none in hot loops; errors carry ids.
**Docs:** each module has `README.md` (purpose, API, owner, budget).
