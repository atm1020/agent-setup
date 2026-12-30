# Copilot and scheduler prompts

Source of truth for the personal prompts previously authored in `~/.pi/agent/prompts`.

- `copilot.md`: conversational Copilot, one per active scope; `/copilot [request]`.
- `scheduler.md`: the scheduler, one per scope (project-wide or a named feature).
- `COORDINATION.md`: project identities, single-owner ledgers, tickets and capacity.
- `WORKTREES.md`: change-owned isolation, sequential handoffs and recovery.
- `RUNNERS.md`: the same workflow in the Herdr app or the Herdr CLI, and how to switch.
- `COMMUNICATION.md`: short briefs, event-only reports and usage measurement.

Run `mc` in a terminal to choose **Copilot**, **Scheduler** or **Scheduler status**, then a project, scope and, for launches, an installed CLI. Choose Copilot for the usual workflow. It runs one or two small tickets directly with one worker, and starts the scheduler for three or more, parallel work, or work while you are away. Say “direct” or “use the scheduler” to choose yourself. Enter `q` to quit a numbered menu.

`mc projects` lists known projects and marks live Copilots and schedulers started by `mc`. Bare `mc` also lists instead of prompting when input or output is redirected. Project folders come from `~/workspace/control-plane/Projects/<id>.md` (`root:`), then `~/herd/AGENTS.md` repo rows, then saved scheduler records, in that order. The picker can also start a project in the current folder. Listing a project does not grant scheduling permission.

### Independent feature sessions

In separate terminals in the project folder, use the same project ID and different feature IDs:

```sh
mc copilot my-project --feature search
mc copilot my-project --feature pipeline-editor
```

In the picker choose **Enter feature ID** for a new feature. Use lowercase letters, digits and hyphens (up to 64 characters). Previously launched features appear in the scope menu. `mc status my-project` shows all running schedulers; add `--feature search` for one.

Each feature has its own conversation and scheduler. The prompts direct each scheduler to `features/<id>/queue.md` relative to the project ledger's directory, with separate reports and worktrees. They do not automatically move existing tasks. Agree on shared resources and worker slots before parallel dispatch (default two slots across the project). `mc` guards launches, not ticket claims or shared writes.

`mc` refuses duplicate live roles within a scope and won't mix project-wide and feature sessions. Reconcile and stop existing project-wide work before switching modes. Sessions started outside `mc` or Copilots started before this guard are not tracked.

### Direct launch

To start Pi directly in a project folder:

```sh
pi --name "Copilot · my-project" /copilot
```

In control-plane, name the project explicitly:

```sh
pi --name "Copilot · my-project" '/copilot Focus on my-project. Brief me; do not dispatch yet.'
```

Or use the launcher, which loads the role as system instructions in Pi, Claude Code, GitHub Copilot CLI or Antigravity CLI (`agy`), so it does not depend on `/copilot`:

```sh
mc copilot my-project                                  # Pi is the default harness
mc copilot my-project "What is blocked?" --harness claude
mc copilot my-project --harness copilot -- --model NAME # flags after -- go to the harness
mc copilot my-project --harness agy
mc scheduler my-project                                 # stays idle until ordered
```

Run `./install.sh --links` once to put `mc` on PATH (`~/.local/bin/mc`); it creates only links and prunes no skills. `mc copilot` starts the Copilot role; `--harness copilot` is GitHub's CLI. `--dry-run` prints the command. Copilot CLI and `agy` have no append flag, so `mc` generates a custom agent under `~/.cache/agent-setup/mc` that only its own sessions load. `mc status my-project` shows running schedulers and their session logs. A scheduler started any other way is not seen. `mc scheduler ... --bg` starts one hidden in Herdr Core, which is how the Copilot launches them in any of these CLIs. Copilot CLI and Claude Code ask before working in a folder they do not trust yet, so approve each project folder once yourself.

The scheduler starts workers with `mc worker`, in any of the four CLIs whatever CLI it runs in itself:

```sh
mc worker coder-bug26 "<brief>" --harness agy --cwd /path/to/worktree
```

Workers run hidden in Herdr Core as children of the terminal that started them, with your normal permission settings, so a CLI that asks before acting will pause for you. Tell the Copilot which CLI workers should use, for example “scheduler in Claude, workers in agy”. The `agy` launch follows its documentation and has not been run live.

On Herdr Core, the scheduler starts independent workers up to capacity (two by default) and runs slow checks in background terminals. `mc worker` puts the launching terminal's ID in each brief so the worker can send its result or blocker back. With Core parent notes enabled and delivery working, the scheduler can end its turn and take the next message instead of polling. Keep the sessions open. If notes are disabled or delivery is uncertain, the scheduler falls back to bounded `hc wait --children any` calls. There is no separate watcher.

The Copilot asks once per project whether one reviewer should check each finished ticket automatically (auto review); say “auto review on” or “off” to change it.

When a code ticket's commits are finished and verified, the Copilot opens them for your own review in a background tab. Say “stop opening reviews” to be asked instead. You can also open one yourself:

```sh
mc review JT-016 --cwd /path/to/worktree --base <commit>
```

This opens the ticket's commits in your own Neovim, in a new Herdr tab, using the `commit-review.nvim` plugin. Install it in Neovim as `atm1020/commit-review.nvim`, or clone it next to this repo. It works like `tuicr`: commits on top, files on the left, one scrolling diff with your comments in boxes under the code.

1. On a line or a selection press `c`, type, and save with `Alt-Enter`. `Tab` switches between issue and question.
2. `gd`, `gr` and your other jumps open the real code in your normal Neovim view of the project, in a second tab. `Space v` switches between the two; `Ctrl-o` also leads back to the diff. That view shows the changes and your comments inline too: `]c` and `[c` move through the changes of all files, `c` comments there as well, and `Space V` hides them. `t` switches the left panel between changed files and the whole project.
3. Back in the review, press `s` to send all comments to the Copilot that opened the review. It passes them to the scheduler, which gets them fixed. If you opened the review yourself, you choose the agent from a list.

To follow the work step by step, press `>` and `<`: each commit is compared with the one before it. `a` goes back to all changes together, and `mc review … --by-commit` starts at the first commit. `D` switches between one column and before and after side by side; `--side-by-side` starts that way.

`?` shows every key. Files are read-only during a review, and unsent comments are kept if you close it. A review is optional: `done` does not wait for it, and it approves no merge or push.

Use a new conversation when switching projects. A briefing does not launch a scheduler. On an authorized task, the Copilot resolves existing ownership and asks for missing harness preferences. The scheduler creates worktrees only for authorized changes and reuses them for sequential review/testing. Two features in one repo can use separate branches/worktrees without two schedulers.

## Installation and edits

The main `install.sh` links `/copilot`, `/scheduler`, and their reference directory into Pi. It removes the retired `/mission`, `/lead`, `/firstmate`, and `/captain` links only if they still point into this checkout at their original targets. It skips unmanaged files. Ask before running the real installer because it prunes other installed resources. `./install.sh --dry-run` previews only. On the initial local migration, preserve all old prompt files in a backup before replacing only these destinations with links. Never overwrite an unrelated file silently.

Edit files here, not generated tool folders. Use `/reload` then invoke `/copilot` again in an idle Copilot to load new instructions. Already-running schedulers do not automatically reload an appended system prompt; apply changes only at an explicit safe handoff or a new reconciled session. Do not start a second scheduler beside a live one to update instructions.

## Scheduler context

Before each new order the Copilot checks the scheduler's context size. After three finished tickets it starts a fresh scheduler, even for related work. A clean new task gets a fresh scheduler at any size above 40,000 tokens. For work that continues the current task, it keeps the same scheduler, and compacts it first when it is over 80,000. A fresh start needs an up-to-date queue and no running workers. A busy scheduler is left alone. This covers Pi, Claude Code and Copilot CLI schedulers in Herdr Core, not `agy`. The size includes the CLI's own instructions and tools, so a CLI that starts large has less room below the limit; tell the Copilot a different limit if it compacts too often.

```sh
python3 ~/workspace/agent-setup/scripts/session-usage.py --context /absolute/scheduler.jsonl
```

## Automatic context cap

`mc` starts Pi and Claude Code sessions with a cap of 100,000 tokens. Above it the session compacts and continues its task. Change it with `--cap TOKENS`, or turn it off with `--cap 0`; Claude Code's lowest cap is about 67,000. It compacts roughly 33,000 below the window it is given, so `mc` adds that; its cap is approximate. Sessions you start without `mc` are unaffected. Pi has no such option, so `scripts/pi-context-cap.ts` lowers the context window that one process sees; its footer therefore shows usage against the cap. Copilot CLI and `agy` offer no fixed cap.

Compaction replaces older messages with a summary, so details can be lost. Workers are told to save findings in their report file after each step.

## Usage report (local, no model call)

Get each participating Pi session file with `/session`. Before a pilot task note `date -u +%Y-%m-%dT%H:%M:%SZ`, then measure afterward:

```sh
python3 ~/workspace/agent-setup/scripts/session-usage.py \
  /absolute/copilot.jsonl /absolute/scheduler.jsonl \
  --since 2026-12-24T12:00:00Z
```

Replace paths and timestamp with actual values. Add `--json` for machine-readable output; include workers explicitly for complete usage. Counts include auxiliary usage and saved branches, with duplicate usage attributed to the first supplied file. Reasoning is not added twice. It prints no transcript text. Inbound Core characters are only a rough communication-volume measure, not token attribution. Invalid/trailing JSON is reported as incomplete telemetry. Costs are recorded estimates, not subscription charges. There is no automatic collector or enforced token cap, and usage totals cover Pi sessions only.

## Limits

These are agent instructions, not a daemon, database or atomic locking service. `mc` starts either role in Pi, Claude Code, Copilot CLI or `agy` (checked against its docs only, not a live install). Separate worker system prompts remain unconfigured. The control-plane Obsidian setup is still a proposal in `../setup-control-plane.md`, not an installed vault. No queue or worktree is created just by installing prompts. Default capacity is per-project, not an enforced global budget. Source validation and scratch installation tests do not establish live multi-project orchestration correctness.
