# QA and performance

Test plans, measurement notes, and release-quality checks live in this directory. The QA & Performance Engineer owns it. Automated tests themselves belong in `tests/`.

- [`qa-strategy.md`](qa-strategy.md) — test pyramid, CI approach, definition of done, and the per-PR merge gate.
- [`performance-budget.md`](performance-budget.md) — proposed 30 fps / 1280×720 / 3 GiB budget. Not measured. Not a merge gate.
- [`ci-tiers.md`](ci-tiers.md) — T0, T1, T2, and T5 on free GitHub runners.
- [`s0-spike-plan.md`](s0-spike-plan.md) — Godot 4.7 spike criteria. Status changes only after a real run.
- [`s0-mac-run-steps.md`](s0-mac-run-steps.md) — copy-paste steps for the owner's MacBook Air M2.
- [`test-layout.md`](test-layout.md) — lib tests under `libs/<lib>/tests`, QA harnesses under `tests/`, root CMake owned by the Architect.
- [`windows-testers.md`](windows-testers.md) — three independent Windows JSON results before any Windows-support claim.
- [`bug-report-template.md`](bug-report-template.md) — template for filing a defect.
- [`honesty-rules.md`](honesty-rules.md) — what “tested”, “committed”, and “pushed” mean.
- [`deliverable-review-checklist.md`](deliverable-review-checklist.md) — how to check another agent’s claims against the remote.
