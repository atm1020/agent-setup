# Obsidian adapter

Tickets live in the vault `control-plane`, one note per ticket at `Tickets/<PREFIX>-<number>.md`. The rules in [`SKILL.md`](SKILL.md) apply; this file only says how to carry them out. To set up a project's board, import tickets, or add a tag or filtered board, follow [`BOARD-SETUP.md`](BOARD-SETUP.md).

## Vault access

Use the official CLI, always with the vault first and an exact path:

```sh
obsidian vault=control-plane read path=Projects/jenktui.md
obsidian vault=control-plane base:query path=Tickets.base view=Ready format=json
obsidian vault=control-plane property:set path=Tickets/JT-001.md name=status value=review
obsidian vault=control-plane append path=Tickets/JT-001.md heading=Activity raw content='- 2026-01-01: what changed'
```

- **Judge success by the output, never the exit code.** Failures print `Error: ...` or `Vault not found.` and still exit 0. Read the note back after a change that matters.
- Run commands one at a time. The CLI needs the Obsidian app and starts it if it is closed. If the CLI or the vault is unavailable, say so and stop; do not fall back to another tracker.
- Pass note bodies with `raw` and real newlines, so backslashes survive. Quote them so the shell expands nothing.
- Never use `create ... overwrite`, `eval`, or whole-note rewrites on an existing ticket. For a body edit the CLI cannot target, edit only those lines of the file.

## Features

Each feature is a note at `Features/<feature>.md` with the properties `project`, `status`, `branch` and `base`. A ticket joins a feature by naming that note in its `feature` property.

- List them with `base:query path=Features.base view="All Features" format=json`. The `This Feature`, `Project Features` and `Feature Board` views work only inside a note, so never query them from the CLI.
- **New feature:** read `Templates/Feature.md`, fill in `project`, `base` (the project's `default_branch` unless its note or the user says otherwise), `created` and the goal, then create the note with `create path=Features/<feature>.md raw content=...`. Use a lowercase-hyphen name that is unique across projects, and check the `Created:` output as for tickets. Leave `branch` empty until the branch exists or the user names one.

## Publish tickets

Create the notes in dependency order, blockers first:

1. List IDs with `files folder=Tickets`. Continue from the project's highest number, padded to three digits. Never reuse a number. `000` is a sample.
2. Create each note with `create path=Tickets/<ID>.md raw content=...`, using the format below.
3. Check that the output is exactly `Created: Tickets/<ID>.md`. If the ID was taken, Obsidian creates `<ID> 1.md` instead: delete only that reported copy, list the IDs again and take the next free number.
4. Finish by querying the `By Feature` view and reporting the IDs, titles, feature and dependencies.

```markdown
---
title: "Short descriptive name"
project: jenktui
feature: cli-trigger
type: feature
status: ready
priority: medium
agent:
branch:
depends_on: []
created: 2026-01-01
tags: [jenkins]
---

## Description

What to build: the end-to-end behaviour, from the user's perspective. Link the source spec or issue if there is one.

## Acceptance criteria

- [ ] Criterion 1

## Implementation notes

## Verification evidence

## Activity
```

- `project` is the project note's name. `created` is today's date.
- `feature` is the feature note's name, or empty. It must belong to the same project.
- `tags` copies the feature note's `tags`, which colour and filter the boards. Leave it out if there are none.
- `depends_on` holds the blocking edges as ticket IDs, for example `[JT-001, JT-002]`. It replaces a "Blocked by" section.

## Read and change tickets

- **Views** in `Tickets.base`: `Overview`, `By Feature`, `Backlog`, `Ready`, `In Progress`, `Blocked`, `Review`, `Completed`. Filter the results by project, and by feature if one is named.
- **Status, agent and branch:** `property:set` on the ticket.
- **Evidence and activity:** append under `Verification evidence` and `Activity`, starting each Activity line with the date.
