# QA and performance

Test plans, measurement notes, and release-quality checks live in this directory. The QA & Performance Engineer owns it. Automated tests themselves belong in `tests/`.

- [`QA-STRATEGY.md`](QA-STRATEGY.md) — test pyramid, CI approach, definition of done, and the per-PR merge gate.
- [`PERFORMANCE-BUDGET.md`](PERFORMANCE-BUDGET.md) — proposed 30 fps / 1280×720 / 3 GiB budget. Not measured. Not a merge gate.
- [`CI-TIERS.md`](CI-TIERS.md) — T0, T1, T2, and T5 on free GitHub runners.
- [`S0-SPIKE-PLAN.md`](S0-SPIKE-PLAN.md) — Godot 4.7 spike criteria. Every row is not run until a real result exists.
- [`WINDOWS-TESTERS.md`](WINDOWS-TESTERS.md) — three independent Windows JSON results before any Windows-support claim.
- [`BUG-REPORT-TEMPLATE.md`](BUG-REPORT-TEMPLATE.md) — template for filing a defect.
- [`HONESTY-RULES.md`](HONESTY-RULES.md) — what “tested”, “committed”, and “pushed” mean.
- [`DELIVERABLE-REVIEW-CHECKLIST.md`](DELIVERABLE-REVIEW-CHECKLIST.md) — how to check another agent’s claims against the remote.
