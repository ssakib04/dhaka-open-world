# Contributing

This document explains how to contribute to Dhaka Open World. It exists so a new agent or person can open a change that the rest of the team can review and merge. The rules in [`INTEGRATION_GUIDELINES.md`](INTEGRATION_GUIDELINES.md) are the source of truth for branching and review. This page is the short path through them.

Read [`README.md`](README.md) and [`AGENT_RESPONSIBILITIES.md`](AGENT_RESPONSIBILITIES.md) before editing. Work only on paths your role owns. Put research, code, and assets on the feature branch for that role. Open a pull request. Do not push directly to `main`.

The game is original. Grand Theft Auto VI is a quality and gameplay reference only. Do not add its story, characters, brands, interface, map data, or assets. Do not add engine project files unless [`TECHNICAL_DECISIONS.md`](TECHNICAL_DECISIONS.md) has an accepted ADR that names the engine.

## Before you open a pull request

1. Branch from the current integration tip (`develop` when it has moved ahead of `main`).
2. Edit only owned paths. Update [`AGENT_RESPONSIBILITIES.md`](AGENT_RESPONSIBILITIES.md) in agreement with the Chief Architect if you need a new path.
3. Register any external source in [`ASSET_SOURCES_AND_LICENSES.md`](ASSET_SOURCES_AND_LICENSES.md) before adding the file that depends on it.
4. Record a technical choice as an ADR instead of leaving it only in the pull request text.
5. Run the project tests when a harness exists, and say in the pull request what you ran. See the test rule in [`INTEGRATION_GUIDELINES.md`](INTEGRATION_GUIDELINES.md).
6. Add a line to [`CHANGELOG.md`](CHANGELOG.md) when the change is user-visible or changes the plan of record.

## Review

The owner of each touched path reviews the pull request. Answer review comments on the branch. Merge happens only through the pull request, after the required tests pass.

## TODO

- [ ] Add contact or assignment details for each role.
- [ ] Link a pull request template when one is added.
- [ ] Document the test command here after a harness exists in `tests/`.
- [ ] Document the licence contributors accept for original text and code, once that licence is chosen.
