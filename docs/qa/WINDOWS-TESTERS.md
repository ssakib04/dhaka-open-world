# Windows testers

The demo is meant to ship on Mac and Windows. The only development machine is the owner's MacBook Air M2 with 8 GB unified RAM. There is no second PC and no GPU CI, so nobody on this project can measure Windows frame time locally.

ADR-010 (read from `feature/architecture` at `57b2845`, still an open pull request) says Windows performance is covered by community testers, not by a local run.

## What a tester does

1. Download the `s0-windows-export` artifact from a T5 run once one exists. Until that artifact exists, there is nothing to test.
2. Run the build, then run `python tools/qa/perf_run/perf_run.py` as described in `tools/qa/perf_run/README.md` if they are measuring the spike from a checkout. The exported game does not yet embed that tool.
3. Open a GitHub issue with `.github/ISSUE_TEMPLATE/windows-tester-report.yml` and paste the full JSON plus what they saw.

No telemetry is sent. The JSON is opt-in.

## Release gate

Do not claim Windows support until **three** independent results exist.

A result counts only when all of the following are true:

- The JSON validates against `tools/qa/perf_run/schema/perf_result.schema.json`.
- `synthetic` is false and `heat_soaked` is true (a windowed run of at least 15 minutes, not the stub and not headless).
- The machine is the tester's own computer (`own-machine` is "Yes" on the form).
- The CPU or GPU string differs from the other counted results.
- The numbers meet the proposed budget, or the issue states the shortfall in frame time or memory.

A stub or a headless JSON does not count. A Windows driver string will not be Metal. That does not make the file synthetic. It also does not make it an M2 result. Reviewers compare the raw fields to the proposed budget and do not call the budget accepted.

**Count so far: zero.** No tester JSON has been received.
