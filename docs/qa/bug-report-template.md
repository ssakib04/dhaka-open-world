# Bug Report Template — Dhaka Open World

Use this template for every defect that is filed against the project. Fill every section you can. If a field is unknown, write **unknown** — do not invent a value. If a step was not actually run, do not say it was.

Copy from “Title” downward into the issue tracker (or a markdown file) once a tracker is chosen.

---

## Title

`[<area>] <short, observable failure>`

Area examples: Streaming, Vehicles, Player, NPC, Traffic, UI, Save, Perf, Audio, Input, Build, Tools, Data, Geo. Example: `[Streaming] Chunk behind camera does not unload on Mirpur 10 / Mirpur 11 seam`.

## Meta

| Field | Value |
| --- | --- |
| ID | (tracker id, once one exists) |
| Severity | Blocker / Critical / Major / Minor / Trivial — see scale below |
| Priority | P0 / P1 / P2 / P3 (set with GTA-1 or the owner; severity is not automatically priority) |
| Status | New |
| Component / area | |
| Milestone (if known) | 1 Research / 2 Prototype / 3 Living city / 4 Gameplay / 5 Expansion / 6 Polish |
| Location in opening district | Mirpur 10 / Mirpur 11 / Pallabi / Agargaon / seam / unknown / N/A |
| Found in commit | Full SHA, not a branch name alone |
| Found in build | Artifact name or “local editor”, plus date (Asia/Dhaka) |
| Found by | |
| Date found | YYYY-MM-DD (Asia/Dhaka) |
| Regression? | Yes / No / Unknown — if yes, last known good SHA if verified |

### Severity scale

- **Blocker:** Crash, data loss, unbootable build, or a playable-path stopper with no workaround.
- **Critical:** Major system broken (streaming, player, vehicles, save, input) but a narrow workaround exists, or a severe accepted-budget breach on target hardware.
- **Major:** Feature wrong or incomplete in a common path; quality clearly below intent.
- **Minor:** Edge path, limited visual or UX issue, modest perf deviation.
- **Trivial:** Typo, very rare cosmetic issue.

## Environment

| Field | Value |
| --- | --- |
| OS and version | |
| CPU | |
| GPU and driver | |
| RAM | |
| Display resolution / window mode | |
| Quality preset | |
| Engine / editor version | (once an engine ADR is accepted) |
| Input device | Keyboard/mouse, pad, etc. |
| Other | Mods, overlays, debug flags |

## Steps to reproduce

Numbered, starting from a known state (fresh boot, known save, or named fixture). A stranger should be able to follow this without voice chat.

1.
2.
3.

Reproducibility: Always / Intermittent (N of M attempts) / Once / Unknown

## Expected result

What should have happened, citing a doc, ADR, or an accepted budget if one applies.

## Actual result

What happened, including exact wording of errors and on-screen text.

## Evidence

Attach or link what you actually captured. Do not claim a log or trace that is not attached.

- [ ] Screenshot or video
- [ ] Callstack / crash dump
- [ ] Game or editor log (path and SHA)
- [ ] Perf trace or frame-time capture (if perf-related)
- [ ] Memory capture (if memory-related)

## Impact and workaround

- Player or developer impact:
- Workaround (or “none found”):

## Notes

Hypothesis, related issues, bisect notes. Label speculation as speculation.
