# Small messages, measurable usage

## Message contract

The Copilot sends one order per task or coherent batch, not a conversation transcript. Aim for 150 words or fewer. Include project/task ID, goal, authorization (investigate/implement), exact repo/worktree scope, approved harness/model or unresolved choice, acceptance checks, ledger/brief paths and return endpoint. If context is longer, write a bounded brief in an agreed project notes location and send its absolute path. Essential safety constraints must not be dropped to meet the length target.

The scheduler forwards only a decision needed, a new blocker, a material scope/risk change, or a verified final result. Aim for 80 words or fewer:

```text
[project/task RESULT|BLOCKED|DECISION]
Outcome: one sentence.
Checks: passed/failed/not run, with scope.
Decision: exact question or none.
Report: absolute path.
Live work: remaining workers or none.
```

Worker briefs ask for one completion/blocker report with the same fields, not streamed progress. After successful submission the Copilot gives the human one short acknowledgement, then ends its turn. Do not send agent-to-agent acknowledgement messages, reply to routine acknowledgements, copy tool logs or ask for updates already present in the queue. When several results are already ready, combine them into one report; never delay a safety blocker just to batch messages. Include task IDs so distinct events are not mistaken for duplicates.

## Status and waiting

The scheduler keeps a short `## Snapshot` at the top of its existing queue: updated time, current outcomes, active workers, blockers and next action (target 150 words). Update it on meaningful transitions, not on a timer. Copilot reads that section for status, labels stale evidence, and requests a fresh report only when necessary. Detailed reports are read for decisions or verification, not forwarded wholesale.

Keep the queue itself small, because every fresh or compacted scheduler reads it again; one grew to 118,000 characters. When a task finishes, move its history to `notes/<task>/log.md` and leave one summary line with the outcome, commit, worktree and report path. Replace superseded owners, preferences and approvals instead of stacking them. Standing user decisions and open questions stay. Aim for under 15,000 characters.

Only the scheduler supervises workers. In the Herdr app, fill available slots, then yield to reports and parent notifications as described in `scheduler.md`. Use bounded waits in the Herdr CLI, or as a fallback in the app, never shell sleeps or repeated log reads. A timeout is not a reason to send a progress message. Keep the interactive session open: no daemon resumes a closed scheduler.

## Keep your own history small

The model keeps no memory between replies. Before each reply, your CLI sends it your whole conversation again: instructions, messages, and every file and command output so far. One order that takes you ten tool steps sends that history about ten times. You never receive another agent's conversation, only the message it sent, so a short message is cheap but the long history of the agent that receives it is not. This re-reading was 87% of the recorded cost in the first three measured sessions.

Every role reduces it in three ways:

- **Take fewer steps:** make independent tool calls together in one reply.
- **Add less to the history:** bound every command with a filter, `head` or `tail`, and send long logs to a file. Read the section you need, not the whole file, and do not reload a file you already have. Never search or print session JSONL files without a strict limit; one match can be a whole transcript line.
- **Be ready to drop the history:** save state to the queue or report as you go, so that compaction or a fresh session loses nothing.

Never skip a needed check to save tokens.

## Measure before optimizing

Record each agent's actual session JSONL path in the execution record once known (Pi's `/session` identifies it). Do not guess paths from labels, expose credentials, or copy transcripts to the queue. Mark unavailable paths unknown. Before a pilot task record a UTC start time and include only that task's participating sessions when measuring afterward.

Run the local `scripts/session-usage.py` from agent-setup on explicit Pi session files, with `--since <UTC-start>` for a bounded comparison. It reads recorded input, output, cache usage, auxiliary usage and costs without model calls. Compare Copilot and scheduler separately from workers. Raw incoming Core message characters measure message volume only, not exact message tokens. Full session usage includes system prompts, history, tools and reasoning; it cannot isolate the communication share. Cached tokens are not priced like fresh input; recorded USD is not a subscription invoice. No speculative tokenizer estimates or savings claims.

Report totals once at the end of a pilot or on request, not after every message. For comparable tasks track duration, outcome, verification quality and model changes alongside usage; fewer tokens do not prove a better scheduler. A before/after benefit requires comparable runs. Missing telemetry, forks, compaction metadata and unsupported harnesses must be disclosed. Claude Code accounting is not implemented by this Pi-only script.
