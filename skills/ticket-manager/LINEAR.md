# Linear adapter

Tickets are Linear issues, reached through the `linear` CLI from [schpet/linear-cli](https://github.com/schpet/linear-cli). It is a community tool, not made by Linear; these commands were written against v4.3.1. The rules in [`SKILL.md`](SKILL.md) apply; this file only says how to carry them out.

| Here | In Linear |
|---|---|
| Project | Project, in a team that several projects can share |
| Feature | Milestone of that project, named as the feature |
| Ticket | Issue, with Linear's own ID |
| Depends on | `blocked-by` relation |
| Type and tags | Labels |
| Evidence and activity | Comments |

## CLI access

```sh
linear issue view ENG-12 --json --no-pager
linear issue query --team ENG --project "my-service" --state "Todo" --json --limit all --no-pager
linear issue relation list ENG-12 --no-input
linear issue update ENG-12 --state "In Review" --no-input
linear issue comment add ENG-12 --body-file - --no-input
```

- Pass `--no-input` on every write, so a missing value fails instead of prompting. `--dry-run` prints a write without sending it.
- Name the team, the project and the issue explicitly. A team can hold several projects, so a query without `--project` returns other projects' issues too; add `--milestone <feature>` for one feature. Don't rely on `@git` or on the configured team. If the settings name a `linear_workspace`, add `--workspace <name>` to every command; a wrong or missing login then fails instead of reaching another workspace.
- **Exit codes are reliable:** `0` success, `2` bad flags, `3` not found, `4` not logged in, `5` Linear unavailable. After `5` a write may still have happened, so look before retrying.
- For any other command, read `linear skill show` or `linear <command> --help`.
- Installing the CLI and logging in are the user's steps, described under [Log in](#log-in). Never read, print or ask for a key or the pasted login address, and never run `linear auth token`.
- Issue text leaves this machine. Never put credentials, tokens or private log contents in an issue or comment.
- Never delete or archive issues, and never touch issues outside the project's own Linear project.

## Log in

The user does this once on each machine that runs agents; a login is never copied between machines. `linear auth list` shows whether it is done.

- **Desktop:** `linear auth login --oauth`. On Linux the keyring needs `secret-tool` (Debian and Ubuntu: `libsecret-tools`).
- **Remote machine:** run the same command there in a terminal and open the printed link on your own computer. After approving, the browser fails to load a `127.0.0.1` address; paste that address at the CLI's `URL:` prompt.
- **Remote machine without a keyring:** the login cannot be stored unless the user adds `--plaintext`, which keeps it in a file that only their account can read. That is the user's choice; never add it yourself.

A login unused for 30 days expires. Agents often run in hidden terminals, so check the login from one before relying on it.

## Statuses

| Status | Linear state |
|---|---|
| `backlog` | Backlog |
| `ready` | Todo |
| `in-progress` | In Progress |
| `blocked` | Blocked |
| `review` | In Review |
| `done` | Done |
| `cancelled` | Canceled |

The project settings can name different states. Set states by name, not by type, because `In Progress`, `Blocked` and `In Review` share the type `started`. For the same reason don't use `issue start`.

Linear can also change states by itself when a linked pull request opens or merges, and an issue ID in the branch name is enough to link one. A merge is not verification, and only the scheduler changes states, so the team should have no such automation. List them; empty `nodes` means none:

```sh
linear api 'query($k:String!){teams(filter:{key:{eq:$k}}){nodes{id gitAutomationStates{nodes{event state{name}}}}}}' \
  --variable k=ENG --no-input
```

If there are any, ask the user to turn them off in the team's settings. Link pull requests with `References ENG-12`, never `Fixes`, and report any issue that reached Done without evidence.

## Features

A feature is a milestone of the Linear project. Its description starts with these lines, followed by the goal:

```markdown
Status: planned
Branch: feat/cli-trigger
Base: main
```

- **List:** `linear milestone list --project "my-service" --json --no-input`. **Read:** `linear milestone view <id> --json`.
- **Create:** `linear milestone create --project "my-service" --name "cli-trigger" --description "..." --no-input`. Check the list first, so a repeated run creates no duplicate.
- **Status:** the `Status:` line holds `planned`, `active`, `merged` or `cancelled`. Linear's own milestone progress only counts finished issues; it does not mean merged.
- **Changing the status, branch or base:** `milestone update <id> --description` replaces the whole description, so read it first and change only that line.

## Publish tickets

1. Query the project's issues, narrowed to the feature if there is one, and compare titles so a repeated run creates no duplicates.
2. Create each issue in dependency order, blockers first, and take its ID from the output. Always pass `--project`; leave out `--milestone` without a feature.

   ```sh
   linear issue create --team ENG --project "my-service" --milestone "cli-trigger" --title "..." --description-file - \
     --state "Todo" --priority medium --label feature --no-use-default-template --no-input
   ```

   The description has `## Description`, `## Acceptance criteria` with checkboxes, and `## Implementation notes`. Priority `critical` is `urgent`. Use `--state "Backlog"` when the ticket has blockers.
3. Add each dependency: `linear issue relation add ENG-13 blocked-by ENG-12`.
4. Read the issues and their relations back, then report the IDs, titles, URLs, feature and dependencies.

Use labels that exist (`linear label list --team ENG`). Ask before creating new ones.

## Claim, update and finish

- **Claim (scheduler only):** check the state and comments for an existing claim, set `In Progress`, then comment `Claimed by <scheduler>, branch <branch>`. Release it with a comment too. Leave Linear's assignee to the user.
- **Evidence:** one comment listing each acceptance criterion with its evidence, plus the commit or `no code`, then set `Done`. Set `In Review` while the result is being checked.
- **Blocked:** comment with the blocker, then set `Blocked`.
- **Editing a description** replaces all of it, so read it first and change only the lines you need.
- **After Done:** read the issue's relations and move its unblocked dependents from Backlog to Todo.

## Set up a project

1. Check `linear --version` and `linear team list --json`. If the CLI is missing, give the user the install steps from the [CLI's README](https://github.com/schpet/linear-cli#install); if the login is missing, those under [Log in](#log-in). Then stop.
2. Ask the user which team and which Linear project to use (`linear project list --team ENG --json`), or whether to create the project, and confirm that the project's ticket text may be stored in Linear.
3. Compare `linear team states ENG --json` with the table above. Usually `Blocked` and `In Review` are missing. Ask the user whether to add them or to choose a mapping. With their approval, add only the missing ones, with the team `id` from the automation check above:

   ```sh
   linear api 'mutation($i:WorkflowStateCreateInput!){workflowStateCreate(input:$i){success}}' --no-input \
     --variables-json '{"i":{"teamId":"<team id>","name":"Blocked","type":"started","color":"#EB5757"}}'
   ```

   Then run that automation check.
4. Write `Projects/<project>.md` in this machine's control-plane folder, `~/workspace/control-plane`. Create the folder if it is missing; without Obsidian it needs only `Projects/` and `Execution/`. Put nothing about tickets or agents in the project's repository:

   ```markdown
   ---
   project: my-service
   tracker: linear
   linear_workspace: my-workspace
   linear_team: ENG
   linear_project: my-service
   root: /absolute/path/to/my-service
   default_branch: main
   ledger: /absolute/path/to/control-plane/Execution/my-service/queue.md
   ---

   ## Repositories

   ## Checks

   ## Boundaries
   ```

   Paths are absolute and belong to this machine. Reports go in `Execution/<project>/notes/` beside the queue. Keep an existing ledger if there is one; the scheduler creates a missing one. Add a `states:` map only for names that differ. Never put a key in this file.

Done when the team, project, states and settings file all agree. Creating tickets needs its own approval.
