---
name: herdr-sub-agent
description: Launch a fresh Pi sub-agent in a Herdr sibling pane for a scoped task.
disable-model-invocation: true
---

Delegate the supplied task through [the sub-agent workflow](../sub-agent/SKILL.md). If no task was supplied, ask for one before opening a pane.

Launch a fresh Pi session in a sibling pane without stealing focus. Give it the task, repo path, relevant context, write scope (read-only by default), and how to verify the result. Keep the work local; no commits, remote connections, or further delegation unless explicitly requested.

Collect its findings or changed files, checks run, and blockers. Verify the result before replying.
