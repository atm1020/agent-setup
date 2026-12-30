# Herdr app and Herdr CLI

The workflow runs in either Herdr. Roles, routes, tickets, queue, worktrees and reports are the same files and rules in both; only the commands differ. The prompts show the app's commands. In the CLI, use this file instead.

## Which one am I in?

| Environment | Runner | Your own address |
|---|---|---|
| `HC_TERMINAL_ID` set | **App**: `hc` and `mc … --bg` | `$HC_TERMINAL_ID` |
| `HERDR_ENV=1` | **CLI**: `herdr` | `$HERDR_PANE_ID` |

If both are set, one is inherited from an outer session: ask the user which to use. If neither is set, you can still talk and plan, but report that you cannot start agents. Record the runner with every endpoint. In the CLI, read the installed `herdr` skill once before the first command.

## The same action in the CLI

| Action | App | CLI |
|---|---|---|
| List agents | `hc ls` | `herdr agent list` |
| Check one | `hc get <id>` | `herdr agent get <target>` |
| Read its screen | `hc read <id> --lines 0` | `herdr agent read <target> --source visible` |
| Send a message | `hc send <id> "<text>"` | `herdr agent prompt <target> "<text>"` |
| Wait, scheduler only | `hc wait --children any` | `herdr agent wait <target> --timeout 120000` |
| Start a worker | `mc worker` | see below |
| Start a scheduler | `mc scheduler … --bg` | see below |
| Run a slow check | `hc run --bg -- <command>` | new tab, then `herdr pane run <pane> "<command>"` and `herdr pane wait-output` |
| Compact | `hc keys <id> / c o m p a c t enter` | `herdr pane send-text <pane> "/compact"`, then `herdr pane send-keys <pane> enter` |
| Stop an agent | `hc kill <id>` | `herdr pane close <pane>`, only for a pane this workflow created |

A `<target>` is the pane ID or the unique agent name. Use the pane ID for routing.

Every new agent gets its own tab, without taking focus. Read the pane ID from `.result.root_pane` in the reply:

```bash
herdr tab create --cwd "$folder" --label "$label" --no-focus
```

**Worker.** Start the agent, then send the brief once it is ready. The name is the usual `<role>-<task>`, and the kind is `pi`, `claude`, `copilot` or `agy`.

```bash
herdr agent start "$worker" --kind "$harness" --pane "$pane"
herdr agent prompt "$worker" "$(cat "$brief_file")"
```

Add `-- --model <name>` to the start only for a model the user chose. `mc worker` normally adds these to a brief, so add them yourself: “Save findings to your report after each step, because your context may be compacted. Limit command output. When done or blocked, save the report first, then run `herdr agent prompt <your pane ID> "<worker>: <outcome or blocker; report path>"` once.” Workers started this way have no token cap, so keep the brief to one small stage.

**Scheduler.** Write the order to a file and start `mc` without `--bg` in the new tab. That keeps the scheduler's role prompt, token cap and the check against a second scheduler.

```bash
herdr pane run "$pane" "mc scheduler $project_id \"\$(cat '$order_file')\" --harness $harness --cwd '$scheduler_dir'"
```

Add `--feature <id>` for a feature, and put your pane ID in the order as the return address.

**Neovim review.** `mc review` opens its own tab only in the app. In the CLI, save its command and run it in a new tab. The plugin can send comments only through the app, so ask the user to press `y` to copy them and paste them to you.

```bash
mc review "$ticket" --cwd "$worktree" --base "$commit" --dry-run > "$review_file"
herdr pane run "$pane" "bash '$review_file'"
```

## Differences to respect

- The CLI does not tell you when an agent blocks or exits. The scheduler uses bounded waits, one worker after another. The Copilot takes one look whenever the user speaks and ends its turn.
- Agents in CLI tabs keep running when their parent ends. Account for them before replacing a scheduler.
- A blocked agent refuses a prompt. Read its screen and take the question to the user.

## Switching between them

Agents stay in the Herdr where they started. To move a project, let the workers finish or stop, close out as for a fresh start until the scheduler says `SAFE TO REPLACE`, stop it there, then start a new one in the other Herdr with the same project, scope and ledger. `mc status` shows a live scheduler started by `mc` in either one, so check it before every launch. For a scheduler in the CLI it cannot show the pane ID; take that from the queue. If the old Herdr cannot be reached, treat its agents as uncertain and ask the user.
