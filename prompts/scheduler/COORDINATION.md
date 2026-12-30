# Project coordination

One Copilot and at most one scheduler own each scope. The Copilot runs small jobs directly with one worker, as `copilot.md` describes, only while no scheduler owns the scope. By default that is the whole project. With `mc --feature ID` the scope is one project + feature, and different features may run concurrently. Never mix live project-wide and feature scopes. Verify ownership even for sessions started outside `mc`.

## Feature isolation

Resolve the project's normal ledger as below, then for a named feature use `<project-ledger-directory>/features/<id>/queue.md` and `notes/<task>/report.md` beside that feature queue. Record the project and feature in the queue, orders and worker briefs. Never change the project ledger pointer, take over another feature's endpoints, or automatically split or migrate prior work. Check existing queues, live workers and ticket claims first; stop for reconciliation if any work overlaps or ownership is uncertain.

Keep feature branches and worktrees separate. Qualify worker terminal names by feature and task within the name limit. Never reuse another feature's checkout, ticket claim or shared resource reservation. Coordinate shared writes explicitly or leave them blocked; the launch lock does not serialize work. Counts and limits below apply across the project, not separately to each feature.

## Identity and ownership

Use the canonical project root and explicit repository allowlist as identity. In a control-plane vault, select the project from `Projects/<project>.md`, never from the vault's working directory alone. Record a stable project ID, canonical paths, features and task IDs. A repository is not in scope merely because it is a sibling directory or linked in a note.

Read the current charter and queues before creating state. Preserve an existing ledger and its live owner. For an approved fresh control-plane project, use `Execution/<project>/queue.md` and `Execution/<project>/notes/<task>/report.md`. Store that ledger path in its project note. Without control-plane, retain the existing project queue; if none exists, use `.herdr-scheduler/queue.md` for a single repo or `queue.md` in an approved multi-repo control folder. Never move or split `~/herd/queue.md` or another shared ledger without approval and reconciliation of its owner. A project already covered by that shared ledger needs explicit reconciliation and approval before splitting into features.

The scheduler alone writes its execution queue. The Copilot sends orders and reads status; it never mutates queue state, and it claims a ticket only for a direct job. On startup the Copilot records the launch result in its conversation and passes the project identity, authoritative ledger path and return address to the scheduler. The scheduler persists its harness, selected model/default, session/socket or Core identity, terminal/pane IDs and worker endpoints. Verify live identity against records before sending or resuming; an unreachable endpoint is uncertain, not dead. Prevent duplicate startup by inspecting both records and live agents, using a unique scope-qualified Core name. These are ownership conventions, not an atomic locking service; ambiguous or simultaneous claims stop for resolution.

## Tickets and capacity

When ticket management is installed, tickets own scope, priority, dependencies and acceptance criteria. Queue entries own execution status, worktrees, workers and verification. Link by project-qualified ticket ID; do not mirror runtime status into a second queue. The scheduler moves each ticket through its states as `scheduler.md` describes, and the Copilot does so for a direct job, whose execution details live on the ticket instead of a queue; a worker's completion advances it to review, and verification by whoever runs the job to done. `ready` is eligibility, not permission to dispatch. Require accepted dependencies and needed changes present in the worktree base before dependent work.

Default to two active worker slots per project across all features. Live blocked or cancelling workers retain slots. A reviewer uses one slot, like any other worker. Do not promise a global cap from separate Markdown ledgers. If a global cap is requested, ask the user to allocate fixed per-project quotas whose sum respects it; reserve quotas for uncertain/live projects until reconciled.

Projects sharing repositories must coordinate shared Git mutations (fetch, branch operations, worktree registry) even with separate checkouts. Ports, databases, migrations, registries and deployment environments also need explicit exclusive ownership or independent instances. Serialize uncertain overlap; do not implement a file-based lock by checking then writing. New cross-project dependencies or collisions are decisions for the user, relayed through the Copilot.

## Visibility

Use `Copilot · <project>` and `Scheduler · <project>`, appending ` / <feature>` in feature mode. Worker display names start with the worker role, followed by project/task. Core names are lowercase, unique and at most 32 characters. Route by verified IDs, not names. Prefer existing project Herdr spaces; create layout only when requested. A new task does not require a new space or a scheduler.
