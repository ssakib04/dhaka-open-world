# Integration Guidelines

This document is how changes reach the shared branches of Dhaka Open World. It exists so parallel agents can merge without overwriting each other. The bootstrap commit on `main` is the one direct push this policy allows. Every later change is a reviewed pull request.

## Branches

`main` holds the latest integrated state the team treats as the source of truth. `develop` is the integration branch for ongoing work and is created from `main`. Feature branches are created from `main` at bootstrap and track the role that owns them:

| Branch | Who integrates there |
| --- | --- |
| `develop` | Integration of reviewed feature work before it is promoted |
| `feature/architecture` | Chief Architect |
| `feature/city-geography` | Geo Researcher |
| `feature/world-generation` | World Generation Engineer |
| `feature/environment` | Environment Art Director |
| `feature/vehicles` | Vehicle & Traffic Engineer |
| `feature/npc-ai` | NPC & Behaviour Engineer |
| `feature/gameplay` | Gameplay Engineer |
| `feature/missions` | Story & Mission Designer |
| `feature/audio` | Audio & Immersion Designer |
| `feature/optimization` | QA & Performance Engineer |

Start new work from the current integration tip the team is using (`develop` once it is ahead of `main`; `main` while they still match). Do not open a second long-lived branch for the same role.

### TODO

- [ ] Decide whether feature branches merge to `develop` only, or also open a promotion pull request from `develop` to `main`.
- [ ] Decide when a feature branch is reset or rebased onto the integration tip.
- [ ] Protect `main` in the forge so a direct push is rejected. This document is the team rule until that protection exists.

## Pull request review

Every change after bootstrap is a pull request. The path owner listed in [`AGENT_RESPONSIBILITIES.md`](AGENT_RESPONSIBILITIES.md) reviews changes to their paths. A change that touches several owners needs each owner’s review. The author describes what changed, which milestone it serves, and how they checked it.

### TODO

- [ ] Set the number of approving reviews required.
- [ ] Define how to request a review from a role that is not staffed yet.
- [ ] Add a pull request template once the team wants required headings.

## No direct pushes to main

After the bootstrap commit, nobody pushes commits straight to `main`. Updates to `main` arrive by a merged pull request. The same rule applies to rewriting history on `main`.

### TODO

- [ ] Enable forge branch protection or rules that reject direct pushes to `main`.
- [ ] Record the bootstrap commit SHA in [`CHANGELOG.md`](CHANGELOG.md) if the team wants the exception cited by hash.

## Tests required before merge

A pull request merges only when the tests that cover the change have passed. The repository does not yet contain a test harness or an engine, so there is nothing to run for document-only bootstrap. Once `tests/` contains a harness, that harness must pass on the pull request before merge. Until then, the author writes in the pull request what they verified by hand, and the reviewer checks that statement.

### TODO

- [ ] Name the test command after an engine and harness exist.
- [ ] Require that command in continuous integration before merge.
- [ ] Define which document-only changes still need a test once the harness exists.

## One owner per path

Each path has one owning role in [`AGENT_RESPONSIBILITIES.md`](AGENT_RESPONSIBILITIES.md). Authors do their own work on paths they own. A change that needs another path asks that owner to make it, or includes that owner as author of their part. New directories are added to the ownership table in the same pull request.

### TODO

- [ ] Define the exception process when the owner is blocked and a deputy must land a fix.
- [ ] Add new top-level paths to the table before they accumulate files.
