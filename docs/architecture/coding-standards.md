# Coding standards (Proposed)
**C++ (UE + Libs):** C++20; Epic coding standard for UE modules (`F/U/A/I/E` prefixes, `Dow` namespace for libs: `dow::<module>`); `clang-format` + `clang-tidy` configs in repo root; no raw `new/delete` in Libs (use `std::unique_ptr`/value types); no exceptions in Libs (return `Result<T,Error>`); no global mutable state; no UE includes in `Libs/`; one class per header; public headers in `Public/`, internals in `Private/`; every public function documented (what, units, thread-safety).
**Threading:** Libs are thread-compatible; sim data accessed by Mass processors must be POD-like fragments. State threading model in module README.
**Units:** metres, seconds, radians, kg in Libs and data files; conversion only in the UE adapter. Name suffixes when ambiguous (`speed_mps`, `yaw_rad`).
**IDs:** 64-bit stable ids (`DowId`) never reused; strings only at tool boundaries.
**Python (Tools/):** 3.11, type hints, `ruff` + `mypy --strict` for new code, `pytest`; CLI entry points with `--help`, deterministic outputs (sorted keys, fixed seeds), no network access in tools except `Tools/geo`.
**Data:** JSON Schema Draft 2020-12; every file has `schema_version`; canonical formatting (2-space, sorted keys) enforced in CI.
**Blueprints:** no gameplay logic; allowed only as thin generated subclasses (ADR-005).
**Tests:** every PR adds/updates tests; engine-free unit tests (GoogleTest/Catch2) for Libs; UE Automation specs for plugins (`-nullrhi`); contract tests for each public API; perf tests in `/Tests/Perf` with budgets in `/Config/perf`.
**Commits/PRs:** Conventional Commits (`feat(world): …`); PR template with: summary, contract impact, tests run (with command + result), perf impact. Never claim a test passed without CI/log evidence.
**Logging:** `LogDow<Module>` categories; no logging in hot loops; errors carry ids.
**Docs:** each module has `README.md` (purpose, API, owner, budget).
