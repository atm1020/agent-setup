---
name: setup-pstack
description: Configure which models pstack uses per role and at what reasoning budget. Detects your available OpenCode models and writes ~/.config/opencode/pstack-models.md, which pstack's skills read in place of their defaults. Use for /setup-pstack, "configure pstack models", "pstack budget", or changing pstack's model choices.
---

# Setup pstack

Write `~/.config/opencode/pstack-models.md`, which sets pstack's model per role. pstack's skills read it each time they spawn a subagent, so it needs no other wiring.

## Steps

### 1. Detect available models

Run `opencode models`. It prints every `provider/model` you can pass as the `subagent` tool's `model`. If it fails, ask the user to paste the models they have access to. Never write a real slug you have not confirmed is available. The aliases `inherit-parent` and `auto` are always valid even though they are not detected slugs.

### 2. Load current state

The default role-to-model mapping is the file shown in step 5 below. If `~/.config/opencode/pstack-models.md` already exists, read it and treat its `# budget` line and its role values as the current choices. Otherwise start from those defaults. A line whose role is not in step 5, such as `hardest tasks`, `architect runners`, `how explainer`, `reflect tooling`, `reflect judgment, divergent, synthesizer`, or `why investigators`, is from a retired role. Drop it.

A file without the `# defaults: 3` line comes from an older setup. That setup wrote a line for every role, so some of its values are old defaults, not choices. Before step 3, replace these values:

- A `# budget: unlimited` line becomes `large`, because no role runs above `xhigh`.
- A real slug that is not an `openai/gpt-*` model, including any `claude-*`, `gemini-*`, or `grok-*` slug, in `feature, refactoring`, `bug-fix`, `perf-issue`, `hillclimb`, or `swarm workers` takes that role's step 5 default. In a panel role (`arena runners`, `arena cross-judge pool`, `interrogate reviewers`), a list that is not three `openai/gpt-*` entries takes the role's step 5 list.

Every other value is the user's choice and stays, including every `inherit-parent` or `auto` value and any `openai/gpt-*` slug the user set. Tell the user which values you replaced.

### 3. Budget, map, and confirm

**(a) Ask for a budget.** Prefer `question` over free text. Offer these three options with these exact labels, and name the current budget when the file records one. With no file, say that `large` matches the skill defaults.

- `large — xhigh reasoning`
- `medium — high reasoning`
- `small — medium reasoning`

**(b) Apply it.** Build the working table from the skill defaults, and on a re-run keep any role the user changed by model, list, or alias (`inherit-parent`, `auto`). Each role has a target effort, which is its default's effort moved by the budget. `large` keeps it, `medium` lowers it one step, and `small` lowers it two steps, on the ladder `xhigh` > `high` > `medium` > `low`. No role runs above `xhigh`, and a target at the bottom of the ladder stays there. Most defaults are at `xhigh`, and each budget label names where those land. OpenCode sets reasoning effort with a `#effort` suffix: `openai/gpt-6.1-sol#high`. Set that suffix on every `openai/*` entry, panel entries included, to the role's target. `inherit-parent` and `auto` do not change. So `medium` turns `openai/gpt-6.1-sol#xhigh` into `openai/gpt-6.1-sol#high` and `openai/gpt-6.1-sol#high` into `openai/gpt-6.1-sol#medium`, and `small` turns them into `openai/gpt-6.1-sol#medium` and `openai/gpt-6.1-sol#low`.

**(c) Show the roles and confirm.** Show every role with its model, marking any real slug not in the detected set as needing a choice. Also list each line step 2 dropped. Ask whether to accept as-is or change specific roles, offering the detected models plus `inherit-parent` and `auto` (both mean: this role runs on the parent chat model, the model the user picked for the chat) as the options. Prefer `question` over free text. For panel roles (arena runners, interrogate reviewers) the value is a list, and one subagent runs per entry, alias entries included, so the list length sets the count. `arena cross-judge pool` is also a list, but Arena runs one judge. It tries values in preference order, excluding the parent's GPT model regardless of `#effort`. An `inherit-parent` or `auto` value never judges. If no independent model runs, Arena skips the judge and says so. `swarm workers` is the default model for every worker unless a race or comparison assigns another model per arm.

Tell the user that pstack asks before every task that would spawn `openai/gpt-6-astra` (it is very expensive), so astra roles cost nothing until they approve. To never be asked, set those roles to `openai/gpt-6.1-sol`.

### 4. Validate

Every real model written must be in the `opencode models` list (ignore the `#effort` suffix when checking) and at `xhigh` or below. `inherit-parent` and `auto` always pass. If a chosen real slug is not available, stop and ask again.

### 5. Write the file

Write `~/.config/opencode/pstack-models.md` with the `# defaults: 3` line, a `# budget` line with the chosen label and the effort that label names, and one line per role, using the same labels poteto-mode uses. Overwrite the whole file so re-runs stay idempotent. Shape:

```
# pstack model configuration. One line per role. Delete a line to fall back to the skill default.
# `inherit-parent` or `auto` as a value: the role runs on the parent chat model (omit the `subagent` `model`). `#<effort>` sets reasoning effort. Alias entries in a panel list still count toward its fan-out.
# defaults: 3
# budget: large (xhigh)
feature, refactoring: openai/gpt-6.1-sol#xhigh
bug-fix: openai/gpt-6.1-sol#xhigh
perf-issue: openai/gpt-6.1-sol#xhigh
hillclimb: openai/gpt-6.1-sol#xhigh
judgment and prose: openai/gpt-6-astra#xhigh
arena runners: openai/gpt-6-astra#xhigh, openai/gpt-6.1-sol#xhigh, openai/gpt-5.6-sol#xhigh
arena cross-judge pool: openai/gpt-6-astra#xhigh, openai/gpt-6.1-sol#xhigh, openai/gpt-5.6-sol#xhigh
swarm workers: openai/gpt-6.1-sol#high
interrogate reviewers: openai/gpt-6-astra#xhigh, openai/gpt-6.1-sol#xhigh, openai/gpt-5.6-sol#xhigh
```

### 6. Confirm

Tell the user the file was written and that skills pick it up on their next spawn. Re-running this skill updates it.

### 7. Offer a verification skill (optional)

Check whether the project has a way to drive the real app for proof (a `verify-*` skill, or an existing harness). If not, offer once: "want a project-local verification skill, so agents can drive the app the way a user does and prove changes work? I can generate one with /create-verification-skill." On yes, invoke `/create-verification-skill` (resolves wherever pstack is installed: workspace, user, or plugin). On no, move on without pushing.

### 8. Offer a formal verification skill (optional)

Check whether the project already has a formal verification skill (a project skill that runs a model checker, a proof, or another verifier against the code). If not, offer once: "want a formal verification skill, so agents can prove a key property of your code holds in every case in scope, not only the cases tests reach? I can generate one with /create-formal-verification-skill." On yes, invoke `/create-formal-verification-skill` (resolves wherever pstack is installed: workspace, user, or plugin). On no, move on without pushing.
