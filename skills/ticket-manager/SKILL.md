---
name: ticket-manager
description: "Manage a project's tickets in its tracker: the control-plane Obsidian vault by default, or Linear through the linear CLI, for example for projects on remote machines. Use when the user asks to turn a conversation or plan into tickets, split a feature into dependent tasks, show ready, blocked or review work, start, update or accept a ticket such as JT-001, group a project's tickets by feature, set up a project's ticket board or its tags and filters, choose or change a project's tracker, import existing tickets, or resume ticketed work."
---

# Ticket manager

This file holds the rules every tracker follows. An adapter says how to carry them out in one tool:

| `tracker` | Adapter | Use for |
|---|---|---|
| `obsidian` (default) | [`OBSIDIAN.md`](OBSIDIAN.md) | Projects on the machine that has the `control-plane` vault |
| `linear` | [`LINEAR.md`](LINEAR.md) | Projects worked on from a machine without the vault, such as a remote one, or any project the user chooses |

Resolve the project first, then read its adapter in full before touching a ticket.

- **Creating tickets:** read the `to-tickets` skill in full and follow it, including its approval step. It will not appear in the skill catalog; use `~/.agents/skills/to-tickets/SKILL.md`, or `~/.claude/skills/to-tickets/SKILL.md` if that is missing. Then publish as the adapter describes.
- **Running tickets:** `herdr-scheduler` or the scheduler for that scope (project or feature) dispatches and supervises work; the Copilot does so for a small direct job. This skill never launches workers.

## Resolve the project

A project has one settings record, naming its tracker, repositories, default branch, checks, boundaries and ledger:

1. **In the control-plane folder:** the `Projects/*.md` note the user names, or whose `root` matches the main checkout. A note without `tracker` means `obsidian`. The folder is `~/workspace/control-plane` on every machine that runs agents: the Obsidian vault where there is one, otherwise a plain folder that needs no Obsidian. Read and edit it as files unless the tracker is `obsidian`.
2. **In the repository:** `docs/agents/project.md` in the main checkout. Use it only if it already exists; never create one.

Each machine has its own control-plane folder and queues, so run a project's agents on one machine at a time.

If both exist and name different trackers, stop and ask. If neither exists, ask which tracker the project uses before registering it, then follow that adapter's setup. Never guess a tracker or prefix, or put tickets under another project.

A project's tickets live in one tracker only. If its CLI, login or vault is unavailable, say so and stop; never fall back to the other tracker, and never copy tickets between them unless the user asks for a move.

## Resolve the feature

A project can have several features in development at once. A feature record owns its `status` (`planned`, `active`, `merged`, `cancelled`), `branch` and `base`, the branch it merges into.

Use the feature the user names. Otherwise propose an existing one, a new one, or none for a small standalone fix, and confirm it as part of the `to-tickets` approval. Never assign it silently from the current Git branch. A new feature's `base` is the project's `default_branch` unless its settings or the user say otherwise; leave `branch` empty until the branch exists or the user names one.

**Branches:** ticket work starts from the feature's `branch` and merges back into it; the feature merges into its `base`. Tickets without a feature use the project's normal base. A ticket's own `branch` records where that ticket is worked on, which may be the feature branch itself for sequential work. Every merge needs the user's approval. Creating the feature branch belongs to the scheduler when work is authorized; it then sets `branch` and `status: active` on the feature.

## Ticket content

Every ticket has a title, a description of the end-to-end behaviour from the user's perspective, acceptance criteria, and its dependencies. It also carries:

- `type`: `feature`, `bug`, `refactor`, `research`, `chore`, `documentation`.
- `priority`: `critical`, `high`, `medium`, `low`. Use `medium` unless the user indicated otherwise.
- `status`: `ready` when nothing blocks it, otherwise `backlog`. This replaces the `ready-for-agent` label.

## Statuses

| Status | Meaning | Set when |
|---|---|---|
| `backlog` | Not eligible yet | Dependencies are open, or the user has not settled it |
| `ready` | Eligible, **not authorized** to run | Every dependency is `done` |
| `in-progress` | A worker is confirmed active | The scheduler, or the Copilot for a direct job, has claimed and verified it |
| `blocked` | Needs a decision or outside change | The blocker is written on the ticket |
| `review` | Claimed complete, being checked | A worker reports completion, or a check needs the user |
| `done` | Verified complete | The scheduler, the Copilot for a direct job, or the user has verified every acceptance criterion and the evidence is on the ticket |
| `cancelled` | Dropped | The user says so, and any live worker is accounted for |

The status always matches the real state of the work. `done` does not mean merged, and gives no permission to merge. The evidence names the commit that holds the result, or says `no code` for work such as research, so that dependents know what their base must contain. When a ticket becomes `done`, move its `backlog` dependents to `ready` if all their dependencies are now `done`. A cancelled dependency does not count as done; ask what to do with its dependents. Record every status change and its reason on the ticket. If the user asks for changes, a ticket in `review` or `done` returns to `in-progress` when a worker is active again.

While a project has a running scheduler, it makes the status changes for dispatched tickets; pass the user's decision to it instead of editing the ticket from another session.

## Requests

- **"Show ready work", "what needs my review?"** List tickets with that status, filtered by project, and by feature if one is named. Report in priority order. This is read-only.
- **"Start JT-001"** Read the ticket, its project settings and its feature. Check that it is `ready`, unclaimed, and that every dependency is `done` with its changes, unless its evidence says `no code`, present in the branch this ticket starts from: the feature branch, or the project's normal base without a feature. Report missing or circular dependencies instead of starting. Then hand the ticket ID, tracker, feature, starting branch and authorization to the existing scheduler for that scope, following the Copilot, scheduler or `herdr-scheduler` instructions already governing the session. Do not start a second one. If none exists, go through `/copilot`, which picks a direct worker or a new scheduler: follow its route if this session is the Copilot, otherwise give the user the `/copilot` request to run. If one may exist but cannot be reached, stop and ask.
- **"How is cli-trigger going?"** Report the feature's branch and status, with its tickets grouped by status. When every ticket is `done` or `cancelled`, say it is ready to merge and ask; set `merged` only after the merge is verified.
- **"Resume yesterday's work"** List `in-progress` and `blocked` tickets, then the project's ledger. Report where they disagree; let the ledger's owner reconcile live workers before anything is restarted.

## Ownership

Tickets own scope, priority, dependencies and acceptance criteria. Features own their branch and base. The ledger named in the project settings owns workers, worktrees and execution state. Link them by ticket ID and keep only short outcomes, the branch and checks on the ticket.

Only the scheduler for a ticket's scope (the project, or its feature), or the Copilot for a direct job when that scope has no scheduler, claims it: it records itself and the ticket's branch, and sets `in-progress`. Reads and writes are separate steps, not a lock, so if a ticket changed unexpectedly or its owner is unclear, stop and ask.
