# Worktree policy

The scheduler decides and records isolation before dispatch. A worktree belongs to an isolated change, not a worker. This policy specializes the scheduler skill's per-implementation-task isolation for this setup; its ownership, recovery and approval safeguards remain in force.

| Work | Isolation |
|---|---|
| External research without code changes | No worktree |
| Read-only investigation | Existing stable checkout; wait if a writer could invalidate the evidence |
| New implementation or bug fix | New isolated worktree and branch by default |
| Review or tests for that change | Reuse its existing worktree once writers stop |
| Independent parallel change, even in the same repo | Separate worktree and branch |
| Sequential follow-up within the same change | Reuse only after verifying ownership, branch, status and prior worker state |

## Create or reuse

1. Resolve the project, feature/change ID, task, affected repos and permitted scope. Read each repo's instructions and status. Inspect `git worktree list --porcelain` and the ledger. Do not adopt an unfamiliar existing worktree or occupied branch by name alone.
2. Record why this task needs a new worktree or can reuse one. Resolve the intended base to a commit and record both ref and SHA. Preserve original checkouts, user edits and branch pointers. Do not move an original checkout off a branch to make a worktree operation succeed. Verify prerequisite changes actually exist at the chosen base.
3. For each affected repo create one worktree on a unique project/change branch. A multi-repo feature is a group of independent worktrees, not one Git transaction. Use established project tooling when available. On legacy Herdr use its discovered worktree commands; on Core/App, use the installed Git CLI if no suitable project helper exists. Verify flags first. Record intent before creation and each result immediately. On partial failure retain and report successful creations; reconcile before retry, never delete unknown or useful partial work automatically.
4. Check the returned path, branch, base and Git common directory against the intended source repo. Confirm the worker's cwd is this worktree, not the control directory or original checkout. Record tool, canonical path, branch, source repo, base, current worker, reserved resources and integration state.

New branch names need not be identical across repos; membership is recorded by change ID. Do not clone replacements, copy working directories or reconstruct missing files to simulate a worktree.

## Handoff within a change

The coder implements, the reviewer reviews, the tester tests: hand the same change worktree between them. Confirm the prior writer is stopped before handing over. Record the reviewed/tested commit and dirty state; fresh commits invalidate earlier review/test evidence. Prefer committed checkpoints on the task branch before review, respecting repo commit rules. Ask if a dirty handoff makes the review target ambiguous; do not auto-commit the user's work.

Two read-only reviewers may share a stable snapshot. Tests may write caches, generated files, lockfiles, databases or ports, so testing is not automatically read-only. Serialize those effects; if simultaneous implementation and testing are necessary, explicitly provision another isolated checkout at the recorded commit and isolate external resources. Even isolated writers can produce merge conflicts later; integration remains a separate authorized operation.

## Keep and recover

On pause or cancellation retain the worktree and account for live workers before releasing reservations. On resume compare records to live endpoints, `git worktree list`, branches, status and reports. Unknown worker state is not permission to reuse its writable checkout.

Finishing a task does not delete its worktree. Pushing, PRs, merging and removal require explicit approval. Before approved removal verify no live users, dirty/untracked files, unintegrated commits or unseen artifacts would be lost. Preserve the branch until integrated or explicitly abandoned. Never force-remove as routine cleanup. Report the exact retained paths and branches to the Copilot.
