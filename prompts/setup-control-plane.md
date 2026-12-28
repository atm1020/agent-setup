# Set up `control-plane` with Obsidian Bases and Herdr

I want one local place to plan work across repositories, see what agents are doing, and review results. Set up `~/workspace/control-plane/` as an Obsidian vault named `control-plane` and the shared home for project-focused Copilot and scheduler sessions. Open only this folder as the vault, never its parent. Keep tickets outside product repositories.

Use the native Obsidian **Bases** core plugin, including its Kanban layout, and the official Obsidian CLI. No community plugins, external trackers, Bitbucket issues, databases, sync services, watchers, or background daemons. A ticket is a Markdown note. Views display its properties; they never store a second copy of its status.

## First turn: inspect, propose, then wait

1. Read `~/workspace/agent-setup/AGENTS.md`, `config/herd/AGENTS.md`, the relevant installer links, and the `herdr`, `herdr-scheduler` (including `QUEUE.md`), `sub-agent`, and `writing-for-agents` skills. Follow the installed Herdr environment and safety checks. If this isn't a managed session, don't inspect or control a live session. Explain how to resume that part inside Herdr.
2. Check whether `~/workspace/control-plane/` already exists. Identify the existing `~/herd` charter, queue, reports, and any active ownership before proposing changes. Verify paths on this machine rather than copying example paths. **Do not create a second active queue.** Propose how to use `control-plane` as the coordinator entry point while preserving the existing ledger and reports. Ask before migrating anything, changing installer links, or replacing a charter. Don't initialize Git in the control room.
3. Check the installed Obsidian version, CLI registration, and native Kanban availability (Obsidian 1.14+). On Linux, distinguish the Snap GUI launcher from the registered CLI. If setup is needed, guide me through enabling **Settings → General → Command line interface**, registering it, and opening the dedicated vault. Never modify my other vaults or delete sockets. Check [CLI commands](https://obsidian.md/help/cli), [Bases syntax](https://obsidian.md/help/bases/syntax), and [native Kanban](https://obsidian.md/help/bases/views/kanban) against the installed version.
4. Show the proposed file tree, ownership of ticket versus scheduler state, changes outside the vault, and any manual steps or limitations. Ask only for consequential decisions. **Wait for my approval before writing files or changing settings.**

## After approval: build the smallest working setup

Start with this vault layout. Keep generated Obsidian settings local. Preserve existing files and make reruns safe.

```text
control-plane/
  AGENTS.md
  Dashboard.md
  Tickets.base
  Tickets/
  Projects/jenktui.md
  Execution/              # per-project ledgers only after ownership is resolved
  Templates/Ticket.md
  Templates/Project.md
  Research/
  Decisions/
  README.md
```

Keep `AGENTS.md` a thin coordinator charter, consistent with `agent-setup`'s source-of-truth and installer rules. Keep the durable ticket data in the vault, not in `agent-setup`. Register `~/workspace/jenktui` as the first project with prefix `JT`. Verify its path, default branch, instructions, checks, and boundaries without modifying it. Project notes should link to relevant documentation and decisions. A project note alone does not grant scheduling permission; respect the coordinator's explicit repository allowlist.

### Tickets

Use one file per ticket, e.g. `Tickets/JT-001.md`. Use the filename stem as the stable ID unless a separate property is necessary. Use real creation dates, consistent property types, and simple text for `status`. Example frontmatter:

```yaml
---
title: Implement CLI trigger
project: jenktui
type: feature
status: backlog
priority: medium
agent:
branch:
depends_on: []
created: 2026-01-01
---
```

Include sections for description, acceptance criteria, implementation notes, verification evidence, and activity. Reference dependencies by stable ticket ID. Keep blockers and decisions understandable after a session ends.

- Status: `backlog`, `ready`, `in-progress`, `blocked`, `review`, `done`, `cancelled`.
- Priority, highest first: `critical`, `high`, `medium`, `low`.
- Type: `feature`, `bug`, `refactor`, `research`, `chore`, `documentation`.

### One Base, multiple views

Limit `Tickets.base` to Markdown notes under `Tickets/`. Exclude templates, project notes, and scheduler files. Configure:

- **Overview:** active tickets across projects, in a table.
- **Global Board:** active work grouped by `status`.
- **JenkTui:** a project Kanban grouped by `status`. Document how to add another project view.
- **Backlog**, **Ready**, **In Progress**, **Blocked**, **Review**, and **Completed:** filtered tables showing the information needed for each stage.

Group Kanban by the editable note property, not a formula, so dragging a card changes the note. Order columns by workflow, not alphabetically. Show title, ID, priority, and assignment without clutter. Keep completed work out of active views. Embed the most useful views in `Dashboard.md` so I can quickly see blockers, reviews, current work, and what's next.

### Copilot and scheduler: one pair per scope

Read `prompts/scheduler/COORDINATION.md` and `WORKTREES.md` from agent-setup. Each scope has one conversational Copilot, one scheduler and one execution queue. A scope is the whole project by default, or one named feature (`mc --feature ID`). Different projects, and different features of one project, may run concurrently; project-wide and feature sessions of one project never overlap. Copilots hand off asynchronously and remain available. The scheduler alone claims its scope's tickets and writes its ledger. Tickets use project-qualified stable IDs, and each project has an explicit repository allowlist.

For approved new projects, store the ledger at `Execution/<project>/queue.md` and reports alongside it in `notes/<task>/`. Record this path and the canonical project identity in `Projects/<project>.md`. Keep existing queue locations until a separately approved migration has reconciled live ownership. A shared old ledger remains single-owner until deliberately partitioned; never launch project schedulers against its active tasks. Control-plane is a dashboard and record store, not another scheduler.

Default to two active worker slots per project. If a global cap is requested, allocate explicit per-project quotas rather than pretending Markdown updates form an atomic global semaphore. Reconcile shared repositories and external resources across projects before parallel writes. Worktrees belong to changes: the coder, reviewer and tester may use one sequentially, while independent concurrent changes get separate worktrees. Finishing a task never authorizes deleting a worktree.

### Agent workflow

Create a reusable `ticket-manager` skill in `~/workspace/agent-setup/skills/ticket-manager/SKILL.md`, not in generated tool directories. Compose it with `herdr-scheduler` rather than rewriting the scheduler. Follow the repo's verification and installation rules. Ask separately before running the real installer because it prunes.

Support requests like “turn this conversation into tickets,” “split this feature into dependent tasks,” “show ready work for JenkTui,” “start JT-001,” “what needs my review?”, and “resume yesterday's work.” Make the skill usable from any working directory.

Use the official CLI for routine ticket operations. Always specify `vault=control-plane` before the command and use exact vault-relative paths. Never rely on the focused note or active vault. Verify syntax locally. Examples:

```sh
obsidian vault=control-plane base:query path=Tickets.base view=Ready format=json
obsidian vault=control-plane read path=Tickets/JT-001.md
obsidian vault=control-plane property:set path=Tickets/JT-001.md name=status value=review
```

Use `create`, `append`, and property commands for targeted changes. Avoid arbitrary `eval` and whole-note overwrites. If the CLI can't safely allocate IDs or claim work concurrently, explain the limitation. Only the scheduler owning a ticket's scope claims it. Never allocate one project's IDs from two sessions at once; if concurrent feature scopes would both need to, stop and ask. Different projects need distinct prefixes. Don't treat separate read and write calls as atomic. Ask before adding a helper; if needed, use only existing repo dependencies. Stop on ambiguous ownership or conflicting edits rather than overwriting them.

### Scheduling and recovery

- Obsidian owns ticket scope, priority, dependencies, and acceptance status. Each project's authoritative scheduler ledger owns live execution details, harness/model selections, worker identity, worktrees, and recovery; preserve an existing shared ledger's owner until an approved partition. Link them by ticket ID. Scheduler completion is not human acceptance.
- Moving a card to `ready` makes it eligible, **not authorized**. Never launch workers just because a property changed. On an explicit scheduling request, check authorization, repository scope, capacity, priority, dependencies, and existing claims. Report missing dependencies and cycles. Require accepted dependencies and any necessary integration into the worker's base branch.
- Follow the scheduler's isolation rules. Record the claim before dispatch, confirm activity before marking `in-progress`, and reconcile uncertain starts before retrying. Keep worker reports in the scheduler's designated location. Have the coordinator record concise outcomes, branch, checks, and blockers on the ticket.
- Verify evidence against acceptance criteria before moving work to `review`. An idle agent is not proof of completion. Mark `done` only after my acceptance. On cancellation or interruption, reconcile live work before clearing assignments. Never automatically relaunch or discard a worktree.
- No real worker launches during setup. No pushes, PRs, merges, external publication, or unrelated repository changes.

## Prove it works and hand it over

Use clearly marked disposable tickets in the dedicated vault. Test creation, query results, project filtering, priority order, dependency handling, duplicate-claim prevention, and interruption recovery without launching real workers. Confirm a CLI property update moves a card and a manual drag changes the property read back by the CLI. Ask me to verify the visual steps if you cannot see them. Test review and acceptance using examples only. Ask before removing sample tickets.

Write a short `README.md` covering daily use, adding projects, agent requests, recovery, and local backups. Finish with the files changed, checks passed, anything unverified, and the exact steps to open the dashboard and start a coordinator session. Distinguish what is installed from what is merely prepared.
