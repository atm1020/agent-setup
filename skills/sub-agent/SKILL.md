---
name: sub-agent
description: "Delegate work to fresh pi sessions in Herdr sibling panes. Use when a skill calls for sub-agents or the user asks to delegate work through Herdr."
---

# Sub-agent

A sub-agent is a fresh pi conversation in a Herdr pane, coordinated by the parent agent. Use this workflow when another skill requests sub-agents; preserve that skill's roles, independence requirements and completion criteria.

## 1. Check the harness

Run `test "${HERDR_ENV:-}" = 1`. If it fails, report that Herdr delegation is unavailable in this session and stop this workflow.

Read `../herdr/SKILL.md` and follow it for CLI discovery, pane layout, agent lifecycle and safety. Check the installed `pi --help` for launch options. Completion: Herdr supports agent kind `pi`, and both CLIs are available.

## 2. Scope the handoff

Assign each child a bounded task. Its prompt must include:

- **Outcome:** the question to answer or behavior to deliver.
- **Context:** repository location, relevant ticket/spec references, decisions already made and any existing working-tree changes it must preserve.
- **Ownership:** read-only review or an explicit set of writable files/areas. Keep concurrent writers' scopes disjoint; serialize work when they need the same files. Parent and child share the working tree, not an isolated checkout.
- **Verification:** relevant commands, agreed test seams and observable completion criteria. Distinguish checks actually run from recommendations.
- **Return:** findings or changed files, verification results and blockers. Reviews should report actionable findings with locations, or explicitly say none were found.

Children inherit repository instructions from their working directory, but not the parent's conversation. Include enough task context to work independently; let the child read linked source material itself. Child prompts must keep commits, dependency changes, external writes and further delegation with the parent unless explicitly assigned.

For independent reviews, give each reviewer the same fixed baseline and its own review axis. Keep reviewers read-only and collect their conclusions separately before synthesizing them.

Completion: every child has an explicit scope and success condition, with no overlapping active writers.

## 3. Launch a fresh pi

Use a sibling pane in the current tab and the parent's working directory, preserving focus with `--no-focus`. Choose the split direction using the Herdr skill's geometry rule; use the pane ID returned by creation.

Start a uniquely named agent in the available shell pane:

```bash
herdr agent start <unique-name> --kind pi --pane <returned-pane-id>
```

Start a new conversation with normal project context and skill loading. Omit continuation, resume, fork and existing-session selectors. Use the default configured model unless the task specifies one; pass requested pi options after `--` using the installed CLI syntax. A fresh conversation is context isolation, not a filesystem or credential sandbox.

Completion: Herdr recognizes the named pi agent and it is ready for a prompt. Inspect startup blocks through the agent surface; leave approval decisions to the user.

## Split a pane in Herdr App

Use `herdr-app` for desktop pane layout and `hc` for terminal and agent processes. If
`$HC_TERMINAL_ID` is set but `$HERDR_PANE_ID` is missing, that’s expected: `herdr pane
split --current` is for the older Herdr TUI.

1. Run `printenv HC_TERMINAL_ID` and `herdr-app ls`. Find the `pane` ID associated with
   your `terminal` ID. They are different IDs.
2. Split that pane explicitly rather than relying on whichever pane is focused:

   ```sh
   herdr-app do pane.split --direction right --pane "$pane_id"
   ```

3. Verify the returned terminal ID appears in `herdr-app ls`.

At the interactive Pi prompt, prefix shell commands with `!`. From an agent’s shell
tool, run them directly. For the installed command reference, run `herdr-app --skill`.

## 4. Dispatch and collect

Submit the scoped task through `herdr agent prompt`. For serial work use `--wait --timeout <milliseconds>`. For parallel work submit each prompt without waiting, then wait for each named agent through `herdr agent wait`.

Read each result with `herdr agent read <name> --source recent-unwrapped --lines <count>`. Inspect state and output after timeouts or stalled submissions before retrying: the original prompt may already have been delivered. Handle blocked approvals according to the Herdr skill.

If the complete result cannot be recovered from terminal history, ask the child to save it to a temporary Markdown file and return its path, then read that file.

Completion: each child's result addresses its assigned success condition, or identifies a specific blocker. An idle/done lifecycle state alone is not proof the task succeeded.

## 5. Integrate

Check findings against the source and inspect writer diffs before accepting them. Run the parent workflow's integration checks; child test claims do not replace cross-scope verification. Resolve conflicting findings explicitly and report incomplete work as incomplete.

Keep commits and user-facing conclusions with the parent unless delegated. Stop reusing a child's context when a new independent review is required: launch another fresh session. Close only panes created by this workflow, and only after their work has finished and results have been collected; preserve panes the user wants to inspect.

Completion: accepted results are integrated and verified, remaining blockers are reported, and child panes are accounted for.
