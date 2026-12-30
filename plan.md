# Plan: `mc queue`, a SQLite queue for the scheduler

Status: proposed, nothing built. Build on `feat/mission-control`, whose `mc` is the live one.

## Why

The queue is a Markdown file that the scheduler reads and edits by hand. Measured on 10 scheduler sessions from 20 to 29 December 2026:

| Measure | Value |
|---|---|
| Replies that touched the queue | 347 of 764 (45%) |
| Text moved through the scheduler that was queue text | 22% |
| Tokens spent on replies that did nothing but queue work | 9.0M of 57.5M (16%) |
| Largest queue file | 118,000 characters, about 63% of it dated history |

So 15 to 20% of the scheduler's tokens is a ceiling, not a forecast: `start`, `accept` and `note` still cost replies. Launching, verifying and talking cost the rest. The other gains are reliability: a worker's result is saved even if its message is lost, two schedulers cannot take the same worker slot, and a replacement scheduler gets a short, correct state.

## What stays the same

- The tracker (Linear or Obsidian) owns tickets: scope, priority, dependencies and acceptance criteria. The queue owns execution only.
- One scheduler per scope, and only it changes tasks. Workers may only report on their own attempt.
- The states: `proposed`, `queued`, `starting`, `running`, `verifying`, `blocked`, `done`, `failed`, `cancelled`.
- A worker's report is a claim. Only the scheduler sets `done`, after checking.
- Briefs and reports stay as files in `notes/<task>/`. The queue stores their paths.
- Herdr, its tabs and your keybindings.

## What the current file holds, and where it goes

| In `queue.md` today | In the database |
|---|---|
| Snapshot | Nothing to write: `mc queue` builds it from live data |
| Current and previous owners, sessions, terminals | `scope` and `attempt`; old owners become history |
| Preferences, approvals, decisions | `note`, with a kind; a new one can replace an old one, so only the current one shows |
| Task table and task sections | `task` and `dependency` |
| Worker endpoint, session, base, commits, report | `attempt`, one row per worker, with its own state |
| Reports and questions from workers | `message`, unread until the scheduler has seen it |
| Dated history lines | `event`, written automatically by each command, shown only on request |

One database for all projects: `~/.local/state/agent-setup/queue.db`, outside every repo and worktree. It uses WAL mode, a 5-second busy timeout and a schema version; an older `mc` refuses a newer database. Every change takes the write lock before it reads (`BEGIN IMMEDIATE`), so no decision rests on an old value. Python's built-in `sqlite3` is enough, so there is no new dependency.

## Commands

For the scheduler:

| Command | Does |
|---|---|
| `mc queue init` | Put a project or feature in the database, once |
| `mc queue` | Current state: running, needs verification, blocked, next, and what the user decided. Approvals and limits always in full; the rest in under about 1,500 characters |
| `mc queue add <task> --outcome … --auth … [--ticket ID] [--after TASK]` | Add an authorized task |
| `mc queue next` | Tasks whose dependencies are done, and the free slots |
| `mc queue start <task> --as coder --harness pi --cwd … --brief FILE` | Reserve a slot, launch through the existing `mc worker` code, record terminal and session |
| `mc queue show <task>` | One task with its attempts and report paths |
| `mc queue answer <task> "…"` | Save the answer to a worker's question, send it, and move the task back to `running` |
| `mc queue accept <task> --evidence …` | `verifying` to `done` |
| `mc queue stop <task> --reason …` or `stop --all` | End the worker, check that it is gone, and free its slot. The only way a working worker is stopped |
| `mc queue set <task> <state> --reason …` | Any other allowed change, such as blocked, failed or cancelled |
| `mc queue note [<task>] --kind decision\|preference\|approval "…" [--replaces N]` | Record what the user decided, in their words |
| `mc queue log [<task>]` | History, only when needed |

For a worker, added to its brief by `mc`:

| Command | Does |
|---|---|
| `mc queue done --report FILE "<what I did, what I found, what is left>"` | Save the result, move the task to `verifying`, tell the scheduler. `--could-not-finish` marks work that could not be completed |
| `mc queue blocked "<question>"` | Save the question, move the task to `blocked`, tell the scheduler |

For you and the Copilot: `mc queue --project <name>` is read-only and replaces reading the file. `--json` serves Mission Control later. `mc queue export` prints Markdown.

## How a task runs

1. The scheduler runs `start`. In one transaction, `mc` checks dependencies and the project's two slots, and records `starting`. Then it launches the worker, labels its terminal with the attempt ID, and records `running`.
2. The worker saves its report and runs `done`. `mc` stores the result first, then sends one line, such as `ATM-12 finished, run mc queue`, to whichever scheduler owns the scope at that moment.
3. The result stays unread, at the top of `mc queue`, until a scheduler has run `mc queue` or `show`. A lost message or a replaced scheduler therefore loses nothing.
4. The scheduler verifies, then runs `accept`, or `start` again with a new brief for fixes. Both first close the worker that reported, if it is idle.

The launch passes the attempt ID to the worker through its environment, so `done` needs no IDs and cannot report for another task.

**Slots.** A worker holds its slot until its terminal is closed, also after it has reported, because it can still change files. `start` counts live terminals as well as database rows, so workers from Copilot direct jobs and from features still on a file count too. Today a direct worker gets no project label, because `mc worker` takes the project only from a scheduler. Step 2 also takes it from the Copilot. A worker whose project is unknown is shown as a warning, never ignored.

**Who may run what.** `mc` looks at the caller's own terminal. The scope's recorded scheduler may run every command. A worker may run `done` and `blocked` for its own attempt. Everyone else may only read, except for the Copilot's `stop` described below. This prevents mistakes; it is not protection against an agent that fakes its environment.

**When the scheduler goes.** Workers keep working. A closed, crashed or replaced scheduler never ends them; only `mc queue stop` does. This changes the Herdr app, where workers now end with their scheduler, so `start` launches them with `--outlive-parent`. In the Herdr CLI it already works this way.

- **Taking over.** The replacement sees every live worker in `mc queue`, with its slot, and does not start that task again. Reports go to the replacement.
- **Questions from Herdr.** Herdr's own crash and blocked notes still go to the old scheduler. While inherited workers are live, the replacement therefore checks `mc queue` after bounded waits instead of only waiting for a message.
- **Stopping.** "Stop" from the user means `stop` for the named tasks, or `stop --all`. The Copilot passes it to the scheduler. If no scheduler is live, the Copilot may run `stop` itself, only when the user asks, so work can always be stopped.
- **After a stop.** Commits and uncommitted files stay in the worktree. The task becomes `cancelled`, or `queued` with `--requeue`. If `mc` cannot prove that the worker is gone, the attempt becomes `unknown` and keeps its slot.

**Repeated and late reports.** Running `done` twice answers "already saved" and changes nothing. `done` is also accepted while the attempt is still `starting`, since a fast worker can finish before `mc` records the launch. A report from a worker that was replaced or cancelled is kept in the history but does not move the task.

**Task and worker are separate.** The task says how far the work is; the attempt says what happened to one worker: `starting`, `running`, `reported`, `stopped`, `failed` or `unknown`. `unknown` means `mc` could not prove it, and it is never treated as stopped.

**Refusals say what to do next.** For example: `ATM-12 is running with coder-atm12. Wait for its report, or run mc queue stop ATM-12.`

**Crashed and waiting workers.** Every `mc queue` call compares running attempts with one `hc ls`. A worker that has gone without a report shows as `stopped without report`; its slot is free, but its task stays put until the scheduler decides. A worker that is idle without a report shows as `idle, no report`, because a permission question can look idle. Nothing restarts by itself. The Herdr app already tells the scheduler about blocked and crashed workers, so there is no heartbeat.

**Failed launches.** An unclear launch stays `starting` and holds its slot until checked, so no task is started twice. The attempt label on the terminal shows whether the worker did start. After three failed starts of one task, `start` refuses until the user agrees.

## What we take from Orca

Read from Orca's source on 29 December 2026 (commit `03ef49f`). Ideas only, no code copied.

| Orca does | We do |
|---|---|
| Saves a worker's message, then only wakes the coordinator; the message waits in the database until read | Same, with one unread flag |
| Addresses messages to the run, not a terminal, and hands unread ones to a new coordinator | Send to the scope's current scheduler |
| Keeps task state apart from worker state, with `start_unknown` and `stop_unknown` | Same, with one `unknown` |
| Accepts a repeated report once and refuses one from an outdated worker | Same |
| Every start passes one claim inside a write transaction, and three failed starts stop the retries | Same, plus our two-slot limit |
| Tells workers that bad test results are a finished task, not a failed one | Added to the worker brief |
| Tells workers to ask the coordinator, never through a local question box it cannot see | Added to the worker brief |
| Warns workers that all worktrees share one `git stash` | Added to the worker brief: use a WIP commit |
| Tells a worker how many commits its base is behind | `start` prints it for the scheduler before launch |

Where we differ on purpose: in Orca a worker's own success report completes the task and unlocks the next ones. Here the scheduler checks first, because a panel once passed 339 tests and still hung.

Not needed: Orca's orchestration is about 104,000 lines, because it also covers paired servers, chats without a terminal, old versions, automatic closing and its own message typing. Herdr already types messages safely, and we run on one machine with two workers. Our version should stay under about 1,000 lines without tests.

## Build steps

Each step is one ticket and works on its own.

1. **Store and read.** `scripts/mc_queue/` with the schema, plus `init`, `add`, `set`, `note`, `show`, `log` and the plain `mc queue`.
   Done when: a real past batch answers what is running, waiting and decided, with every approval and limit in full and the rest in 1,500 characters. `init` refuses a Herdr CLI scope until step 7.
2. **Start workers.** `next` and `start`, reusing the launch code behind `mc worker`, which keeps working for direct jobs. That code now replaces itself with `hc run` and cannot record anything afterwards, so it is first split into a part that launches and returns. Direct workers get a project label. Queue workers start with `--outlive-parent`; direct jobs stay as they are.
   Done when: two `start` calls at the same moment for the last slot give one worker and one clear refusal, a live direct worker counts as a used slot, an unclear launch can be found by its label, and a worker keeps running after its scheduler ends.
3. **Report back and stop.** `done`, `blocked`, `answer`, `accept`, `stop`, unread results and stopped workers.
   Done when: a saved report that the old scheduler never read reaches its replacement, a second `done` changes nothing, a worker that outlived its scheduler reports to the replacement, `stop` ends a worker and frees its slot, a worker cannot run `accept`, and killed and idle workers show up in the next `mc queue`.
4. **Prompts and skills.** First bring the uncommitted prompt edits in this checkout together with `feat/mission-control`, which changes four of the same files: `scheduler.md`, `copilot.md`, `README.md` and `ticket-manager/SKILL.md`. Then change the files listed under "Prompts and skills to change", in one ticket.
   Done when: a scheduler, Copilot and worker each find their commands without reading a file format, no instruction tells an agent to edit `queue.md` for a scope in the database, and `scheduler.md` is shorter than before.
5. **Trial in the Herdr app**, on a small new feature in a project with no other live scheduler. Then decide on the rest.
   Keep it if: queue text falls from 22% to under 8% of what the scheduler handles, total tokens per finished ticket go down, and no result or decision was lost.
6. **Dashboard.** See below. It can start after step 3, because until workers report there is little to show.
   Done when: the tree shows the trial's real tasks and workers, and Enter opens a visible and a hidden worker and the way back works.
7. **Herdr CLI.** `start` opens a tab with `herdr`, the finish line goes through `herdr agent prompt`, and `init` accepts CLI scopes. The dashboard's Enter key uses the CLI's jump.
   Done when: the same task runs start to finish in either Herdr.

Tests use a scratch state folder and a fake `hc`, as the current `mc` tests do.

## The dashboard

A small terminal program in its own Herdr pane, controlled from the keyboard. It shows a tree: project, scheduler, tasks, workers, with the state of each.

| Key | Does |
|---|---|
| Up, down | Move through the tree |
| Enter | Go to that worker or scheduler |
| One key each | Show the task's report; show only what waits for you |

**How Enter works.** Checked on 30 December 2026 with plain shells, not real agents:

| Where the worker is | Command | Checked |
|---|---|---|
| Herdr CLI | `herdr tab focus <tab>`, also across workspaces | Works |
| Herdr app, hidden | `hc attach <terminal>` inside the dashboard's pane; `Ctrl+\` returns to the tree | Works |
| Herdr app, visible | `herdr-app do pane.focus --terminal <id>` | Command exists, not run |

- **Read-only.** It reads `mc queue --json`, never the database, so a change to the tables cannot break it. Decisions still go through the Copilot and scheduler.
- **Go with Bubble Tea**, as a separate program; `mc` stays in Python. It needs its own repository, because this one allows only git, Python and bash.
- **A tree first.** Lines between dependent tasks come later, if the tree is not enough.
- **Mission Control** in the Herdr app already shows an agent graph, and a click opens the terminal. The dashboard adds keyboard control, queue tasks and the Herdr CLI.

## Prompts and skills to change

**The switch.** `mc` knows which projects and features are in the database. `mc queue init --project <name> [--feature ID]` adds one. For any other scope, `mc queue` answers with the path of its old file. So prompts and skills need one rule: run `mc queue` first and use what it says. A single feature can move while the rest of its project stays on the file. `ledger: mc` in the project settings makes the database the default for new scopes.

**One `mc`.** The prompts now call `mc` from the worktree that holds the shared prompt files (`e5c90dc`), while `mc` on PATH is a newer one (`f90b756`). The scheduler and its workers could then run different versions. The prompts change to plain `mc`, and `session-usage.py` is found next to it.

**One place for the details.** `mc queue --help` explains the commands and their options. Prompts only say when to use which command, so the text cannot go out of date in several files.

| File | Change |
|---|---|
| `prompts/scheduler/scheduler.md` | Start with `mc queue`. Dispatch with `next` and `start`, verify with `show` and `accept`, record decisions with `note`, and end work only with `stop`. Take over live workers from an earlier scheduler. Move the instructions for writing the Snapshot, endpoints, session paths and history by hand to `QUEUE.md` |
| `prompts/scheduler/copilot.md` and the shorter draft | Read status with `mc queue --project <name>`. Orders, approvals and preferences still go to the scheduler, which records them. Direct jobs keep using `mc worker` and never touch the queue. A fresh scheduler can start while workers are busy. "Stop" goes to the scheduler as `stop`, since ending the scheduler no longer ends the work |
| `prompts/scheduler/COORDINATION.md` | Who may change what, one scope in one ledger, and slots enforced by `mc`. The path rules apply only to file queues |
| `prompts/scheduler/COMMUNICATION.md` | Workers finish with `mc queue done` or `blocked`. Move the Snapshot rules and the 15,000-character limit to `QUEUE.md`, which file queues still need |
| `prompts/scheduler/WORKTREES.md` | Look up recorded worktrees with `mc queue show` |
| `prompts/scheduler/RUNNERS.md` | Add the same commands for the Herdr CLI in step 7 |
| `prompts/scheduler/README.md` | Explain the queue commands to you, and correct "not a daemon, database or atomic locking service" |
| `scripts/mc` | Worker rules: how to finish, ask and report, with the Orca lessons. Feature scope text: no `features/<id>/queue.md` path for a scope in the database |
| `skills/ticket-manager/SKILL.md`, `LINEAR.md`, `BOARD-SETUP.md` | `ledger: mc` in project settings, and "Resume yesterday's work" reads `mc queue`. Tickets keep owning scope and status |
| `prompts/setup-control-plane.md` | New projects get `ledger: mc` instead of a new `queue.md` |
| `skills/herdr-scheduler/` | `QUEUE.md` takes over the file rules from the prompts and stays until every project has moved. Then make the skill use `mc queue`, or retire it |
| `config/herd/AGENTS.md`, `docs/setup.md` | Update together with `herdr-scheduler`. The `~/herd` control room has no queue today, so it can wait |
| `tests/test_mc.py` | It checks for the `features/search/queue.md` path in the scheduler's prompt; test both kinds of scope |

Vendored skills such as `poteto-mode` have their own queues and stay as they are.

**Order matters.** `/copilot` and `/scheduler` in Pi read `copilot.md` and `scheduler.md` straight from this checkout, while the other shared files and `mc` come from two other worktrees. Release the new `mc` first, then the prompts and skills together. Otherwise an agent could be told to use a command its `mc` does not have.

## Moving over

- Old `queue.md` files stay as they are, as an archive. No automatic import: they are free text and would import badly.
- A scope moves when its next fresh scheduler starts, with no live workers. That scheduler runs `mc queue init`, adds only the open tasks, current decisions, approvals and limits, compares them with the old file, and then puts one line at the top of that file pointing to `mc queue`.
- A scope has one ledger, never both. Going back means `mc queue export` into a new `queue.md`.

## Left out on purpose

- A background service that starts workers by itself. The scheduler still decides. Add it only if the trial shows the scheduler wasting time between tasks.
- A Go rewrite of `mc`, a web view, and syncing the queue between machines.

## Risks

- **Claude Code and Copilot CLI may ask permission** for `mc queue done`, as they can for `hc send` today. Check this in step 3 with each CLI.
- **Forgotten workers.** Work can now go on with no scheduler watching. `mc queue` and the dashboard mark a scope that has live workers but no live scheduler.
- **Free text creeps back** into notes. `mc queue` shows only current notes and shortens long ones; detail belongs in `notes/<task>/`.
- **`mc` is already 1,932 lines.** The queue goes in its own package, like `mc_trackers`.

## Decisions

1 and 2 are recommendations, used in this plan unless the user says otherwise.

1. **Where the queue lives:** only in the local database. `mc queue export` covers reading it in Obsidian.
2. **First trial:** a small new feature in a project with no other live scheduler, in the Herdr app. The user picks which one.
3. **Workers outlive their scheduler.** Decided by the user on 30 December 2026: work continues when the scheduler stops, and stopping it takes an explicit command.
