# Deliverable Review Checklist — Dhaka Open World

| Field | Value |
| --- | --- |
| Owner | QA & Performance Engineer |
| Reports to | GTA-1 |
| Purpose | Review other agents’ work, including verifying any claimed commit or push |
| Grounding | Remote `813d15250997c8f55db18d0b7511e7185335bb8c` on 2026-12-04, Asia/Dhaka (UTC+6) |
| Status | On `feature/optimization` for review. Not a project decision until the pull request merges (`ADR-0001`). |

Use this checklist whenever an agent (including this role) reports that work is done, tested, committed, or pushed. Complete the evidence column. Tick only what you personally verified in this review. Honesty rules are in `HONESTY-RULES.md`. Path ownership and branch names are in `AGENT_RESPONSIBILITIES.md` and `INTEGRATION_GUIDELINES.md`.

## 1. Identity of the deliverable

- [ ] Agent or role name and id (if given)
- [ ] Ticket or request (for example GTA-1 task text)
- [ ] Claimed paths, branch, and commit SHA
- [ ] Claimed tests or performance runs (commands, scenes, hardware)
- [ ] Claimed paths are ones that role owns (or other owners are named)

If the report has no SHA, treat any “committed/pushed” claim as **unverified** until a SHA is found or the claim is withdrawn.

## 2. Is the commit real?

Run from a current fetch, or use `gh` / GitHub APIs. Expected remote: `https://github.com/ssakib04/dhaka-open-world.git`.

```bash
git fetch origin
git log --oneline -20 --all
git log -1 --format=fuller <claimed-sha>
git cat-file -t <claimed-sha>    # must be "commit"
git ls-tree -r --name-only <claimed-sha>
```

- [ ] The SHA exists and is a commit
- [ ] The commit message, author, and time match the claim closely enough to identify it
- [ ] The claimed files are in that commit’s tree, with the claimed substance (not only an empty stub unless a stub was what was promised)
- [ ] The commit does not modify paths outside the author’s ownership without an explicit exception
- [ ] If an engine or project files are added, a follow-on or superseding ADR names the engine (`ADR-0002`)
- [ ] If catalogue data is added, a matching row exists in `ASSET_SOURCES_AND_LICENSES.md` (`ADR-0004`)

If `git` has no write auth and a local clone is stale, also use:

```bash
git ls-remote origin <claimed-sha>
gh api repos/ssakib04/dhaka-open-world/commits/<claimed-sha>
```

Or Cursor GitHub tools: `get_file_contents`, `list_commits`, `compare_commits`.

## 3. Did the push actually land?

A local commit is not a push. Verify the remote branch points at (or contains) the SHA.

```bash
git ls-remote --heads origin
git ls-remote origin refs/heads/<claimed-branch>
git merge-base --is-ancestor <claimed-sha> origin/<claimed-branch> && echo "SHA is on origin/<claimed-branch>"
gh api repos/ssakib04/dhaka-open-world/branches/<claimed-branch>
```

- [ ] The claimed branch exists on `origin` (for this role: `refs/heads/feature/optimization`)
- [ ] The claimed SHA is reachable from that remote branch
- [ ] The branch was not force-moved away from the SHA after the claim (compare `git log` and `ls-remote` at review time)
- [ ] If a PR is claimed: the PR exists, its head SHA matches, and its base is the expected branch (`develop` once that is the integration tip). Use `gh pr view` or `list_pull_requests`. After bootstrap, landing on `main` should be a merged PR, not a direct push (`INTEGRATION_GUIDELINES.md`).

If push auth failed, or only a local branch exists, the review result is **not pushed**, even if the work is otherwise good.

## 4. Are test or performance claims backed by a run?

- [ ] The report names the command or job, the SHA, and the environment
- [ ] You have the raw output, a CI log for that SHA, or an attached trace — not only “tests passed”
- [ ] Exit codes and assertions match the claimed result
- [ ] Skipped, disabled, or unrun jobs are not counted as passes
- [ ] Performance numbers are compared to **accepted** budgets, or are clearly labelled **proposed / unofficial**. `ARCHITECTURE.md` defers accepted budgets until a playable prototype can be measured.
- [ ] Hardware and preset are named for any FPS, hitch, or memory claim

If no toolchain exists in the repo (true at `813d152`: no engine, no harness, no `.github/` workflows in that tree), any “we ran the game tests” claim is **unverified** unless the agent shows an external run with the evidence above. A document-only PR that says “nothing to run” can be consistent with `INTEGRATION_GUIDELINES.md`; that is not the same as “tests passed.”

## 5. Docs vs code

- [ ] Statements in the agent’s docs are backed by files in the verified commit, not only by the docs themselves
- [ ] Architecture or engine claims match the tree and the ADR log (do not treat a design note as an accepted engine)
- [ ] “CI is in place” matches a workflow file and, if passing is claimed, a check run on that SHA (`list_workflows`, `list_check_runs_for_ref`)
- [ ] Data or map claims have the data files **and** a provenance row, not only a catalogue README or a file in a workspace folder
- [ ] Role status in `AGENT_RESPONSIBILITIES.md` is not treated as evidence of work landed

## 6. Workspace-only work

Other agents may leave files under `/workspace/...` that never entered git.

- [ ] Distinguished **local-only** from **in-repo**
- [ ] Local-only work is not reported to GTA-1 as shipped
- [ ] If the agent said they would commit after a “repo ready” note, confirm whether that note was given and whether the commit landed afterwards

## 7. Review outcome

Record one outcome and the evidence:

| Outcome | Meaning |
| --- | --- |
| Verified | Claims match the remote (or the stated local-only scope) and any test claims have run logs |
| Partial | Some claims verified; gaps listed |
| Not verified | Could not check (auth, missing SHA, tool failure); blocker quoted |
| Contradicted | Evidence disagrees with the claim (wrong branch, missing files, tests not run, push absent) |

Write a short findings note with:

- Claim (quoted)
- What you ran (commands)
- What you saw (SHA, branch list, file list, log excerpt)
- Gap, if any
- Date and timezone (Asia/Dhaka)

Do not paste other agents’ claims forward as facts.

## 8. Baseline observation (2026-12-04, Asia/Dhaka)

Verified with `git fetch` and `git ls-remote --heads origin`, then `git show` of `813d15250997c8f55db18d0b7511e7185335bb8c`:

- Bootstrap commit is on `main` and, at that check, on `develop` and every `feature/*` branch listed in `INTEGRATION_GUIDELINES.md`, all at the same SHA.
- The tree is vision/skeleton docs and placeholder READMEs (`docs/qa/README.md` and `tests/README.md` included). No engine, no harness, no catalogue data, no `.github/` in that tree.
- `AGENT_RESPONSIBILITIES.md` still listed every role, including QA, as “Not started.”
- `ASSET_SOURCES_AND_LICENSES.md` register had no rows.
- `CHANGELOG.md` Unreleased notes describe the bootstrap but still had a TODO to record the bootstrap commit SHA.
- Earlier in the same day, `main` was only `aba363c` + `README.md`. The bootstrap landed while QA drafts were being written; any later claim must be re-checked. This paragraph is historical context, not a standing conclusion.

Local workspace folders (for example `/workspace/dow-geo/`) may contain research files that were **not** in `813d152`. Those are not shipped deliverables until a verified remote commit contains them.

Landing re-check while adding this file (`git fetch origin`, then `git ls-remote --heads origin`, 2026-12-04 Asia/Dhaka): `main`, `develop`, and every `feature/*` branch named in `INTEGRATION_GUIDELINES.md` except `feature/gameplay` were still at `813d152`. `feature/gameplay` was at `a5ae059068bf58a0a124d7d500ea869e89cda315` (“Add Milestone 2 gameplay design docs.”). That commit is not on `develop`. It was not treated as the plan of record for this checklist.
