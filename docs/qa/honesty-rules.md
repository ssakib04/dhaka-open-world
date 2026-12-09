# Honesty Rules — Dhaka Open World

| Field | Value |
| --- | --- |
| Owner | QA & Performance Engineer |
| Reports to | GTA-1 |
| Status | In force for this role and for reviews of other agents’ deliverables. On `feature/optimization` for review. Not a project decision until the pull request merges (`ADR-0001`). |
| Grounding | Remote `813d15250997c8f55db18d0b7511e7185335bb8c` on 2026-12-04, Asia/Dhaka (UTC+6) |

These rules exist because multi-agent work will produce docs, commits, and status reports faster than they can be checked. A claim without evidence is not a result. `ADR-0001` already states that a claim not recorded in the repository is not a project decision. This file is not the source of truth until the pull request that contains it is merged. A copy that exists only in a workspace folder is not a commit.

## 1. What “tested” means

A behaviour, build, or budget was **tested** only when all of the following are true:

1. A named test, script, tool, or manual procedure was **actually executed**.
2. It was executed against a **named commit SHA** (or a clearly identified build artifact of that SHA).
3. The **environment** is recorded (machine or CI runner, OS, and, for perf, hardware and preset).
4. The **raw outcome** is available: command plus output, CI log URL, trace, or equivalent — not a paraphrase.
5. “Pass” means the assertions or exit code passed. A crash, skip, timeout, or missing toolchain is not a pass.

The following are **not** testing:

- Writing a test file that was never run
- Writing a performance budget or strategy document
- Reasoning that the code “should” work
- A previous run on a different SHA, unless that is stated and the diff is considered
- A skipped CI job, a disabled test, or a job that did not start
- Someone else saying they tested it, until that run is independently verified or their log is inspected

If only part of the pyramid was run, say which layers ran and which did not.

At bootstrap (`813d152`) there is no engine and no harness. Per `INTEGRATION_GUIDELINES.md`, document-only changes cannot have automated tests run until a harness exists; the author must say what they verified by hand. That hand-check is “reviewed,” not “the test suite passed.”

## 2. What “committed” means

A change is **committed** only when `git log` (or GitHub’s commit API) shows a commit with the claimed SHA or an unambiguous message and author, **in the repository being discussed**, and the tree of that commit contains the claimed files.

Local files in a workspace folder that were never committed are not commits. A planned commit is not a commit.

## 3. What “pushed” means

A change is **pushed** only when the remote actually has it. Verify with at least one of:

```bash
git fetch origin
git ls-remote --heads origin
git ls-remote origin <sha>
git log origin/<branch> --oneline
gh api repos/ssakib04/dhaka-open-world/commits/<sha>
gh api repos/ssakib04/dhaka-open-world/branches
```

Or the equivalent Cursor GitHub tools (`list_branches`, `list_commits`, `get_file_contents`).

A successful-looking local `git push` is not enough if `git ls-remote` or `gh` does not show the SHA on the claimed branch. Auth failures, rejected hooks, or pushing to the wrong remote must be reported as **not pushed**.

`feature/optimization` exists on the remote as of the 2026-12-04 check (it pointed at the bootstrap SHA `813d152`). Existence of the branch is not evidence that later QA drafts have been pushed onto it.

## 4. Forbidden claims

Do not write or report any of the following unless the verification above was done in this session (or a cited earlier session with preserved logs):

- “Tests passed” / “smoke is green” / “within FPS budget”
- “I committed” / “I pushed” / “it’s on feature/optimization” / “it’s on main”
- “CI is set up and passing”
- “The other agent’s deliverable is in the repo” or “their commit landed”
- “Engine X is integrated” when only a doc mentions it, or when `ADR-0002` still says no engine is selected

If verification could not be performed (no auth, network failure, tool error), say **unverified** and quote the blocker. Do not infer success from a lack of an error message you did not inspect.

## 5. How to phrase work that is not yet verified

Use precise language:

- “Drafted locally at `/workspace/dow-qa/docs/qa/…`. Not committed. Not pushed.”
- “Ran `<command>` on SHA `<sha>`; exit code N; output attached.”
- “Did not run tests: no engine or test runner in the repository.”
- “Claimed by <agent> in <path or message>; I have not verified it on the remote.”
- “Proposed budget (not measured).”

## 6. Reviewing others

When another agent claims a test, commit, or push, follow `deliverable-review-checklist.md`. If their docs over-claim, record the claim, the evidence you checked, and the gap. Do not repeat their claim as fact in a report to GTA-1.

## 7. Scope reminder

This role may modify only `docs/qa/` and `tests/` in the repository, and only when GTA-1 has authorized repo commits (via a cloud agent on `feature/optimization`, after the “repo ready” note). Local drafts outside the clone are not repository changes.
