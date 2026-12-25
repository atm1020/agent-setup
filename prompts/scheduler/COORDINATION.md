# Project coordination

One active project has one conversational Copilot and one scheduler. Features and tasks share that project's scheduler, not a coordinator each. Inactive projects need only saved records. Separate projects may run concurrently.

## Identity and ownership

Use the canonical project root and explicit repository allowlist as identity. In a control-plane vault, select the project from `Projects/<project>.md`, never from the vault's working directory alone. Record a stable project ID, canonical paths, features and task IDs. A repository is not in scope merely because it is a sibling directory or linked in a note.

Read the current charter and queues before creating state. Preserve an existing ledger and its live owner. For an approved fresh control-plane project, use `Execution/<project>/queue.md` and `Execution/<project>/notes/<task>/report.md`. Store that ledger path in its project note. Without control-plane, retain the existing project queue; if none exists, use `.herdr-scheduler/queue.md` for a single repo or `queue.md` in an approved multi-repo control folder. Never move or split `~/herd/queue.md` or another shared ledger without approval and reconciliation of its owner. A project already covered by that ledger cannot start a second scheduler.

The scheduler alone writes its execution queue. The Copilot sends orders and reads status; it does not claim tickets or mutate queue state. On startup the Copilot records the launch result in its conversation and passes the project identity, authoritative ledger path and return address to the scheduler. The scheduler persists its harness, selected model/default, session/socket or Core identity, terminal/pane IDs and worker endpoints. Verify live identity against records before sending or resuming; an unreachable endpoint is uncertain, not dead. Prevent duplicate startup by inspecting both records and live agents, using a unique project-qualified Core name. These are ownership conventions, not an atomic locking service; ambiguous or simultaneous claims stop for resolution.

## Tickets and capacity

When ticket management is installed, tickets own scope, priority, dependencies and acceptance criteria. Queue entries own execution status, worktrees, workers and verification. Link by project-qualified ticket ID; do not mirror runtime status into a second queue. The scheduler moves each ticket through its states as `scheduler.md` describes; a worker's completion advances it to review, and the scheduler's own verification to done. `ready` is eligibility, not permission to dispatch. Require accepted dependencies and needed changes present in the worktree base before dependent work.

Default to two active worker slots per project across all features. Live blocked or cancelling workers retain slots. The reviewer's two independent sub-reviewers consume both slots; its coordinating session is additional overhead, not a free executing worker. Do not promise a global cap from separate Markdown ledgers. If a global cap is requested, ask the user to allocate fixed per-project quotas whose sum respects it; reserve quotas for uncertain/live projects until reconciled.

Projects sharing repositories must coordinate shared Git mutations (fetch, branch operations, worktree registry) even with separate checkouts. Ports, databases, migrations, registries and deployment environments also need explicit exclusive ownership or independent instances. Serialize uncertain overlap; do not implement a file-based lock by checking then writing. New cross-project dependencies or collisions are decisions for the user, relayed through the Copilot.

## Visibility

Use `Copilot · <project>` and `Scheduler · <project>`. Worker display names start with the worker role, followed by project/task. Core names are lowercase, unique and at most 32 characters. Route by verified IDs, not names. Prefer existing project Herdr spaces; create layout only when requested. A new task does not require a new space or a scheduler.
