---
description: Start approved handoffs in parallel, then commit the ones the user approves.
---

This looks good. Lets dispatch the handoffs that can start in parallel using Herdr. The setup is as follows:

- Find the session that applies to this set of work (confirm with me if uncertain)
- Create a new tab per handoff
- Within each tab, start the handoff with claude using opus 5.5 medium
- Create a split to the right in each tab which has `tuicr -w` running in the worktree directory it creates (wait for it to exist)
- Make sure no handoff commits, leave everything unstaged so we can review.

As these get done, I will tell you I approve them (or not). For approved handoffs:

1. Get the proper handoff from it. Asking it to write it to a file is a good way to do this.
2. Commit the changes into the proper place as noted in the handoff. Or wherever I specify.
3. Close the Herdr tab for it.

For commits, follow these rules: write the commits in Mitchell style. That means no jargon, semicolons, emdashes, etc. Simple explanations of what was done and why. Include benchmarks if that is relevant (but don't run any, only if it was part of the handoff include what was already run). Include references if necessary. Make the commit message easily understandable and human friendly. Do not use a co-author. Do not push.

As you read their reports, if there are follow ups, improvements or anything, you have my permission to write future handoffs and dispatches as needed.

<!-- The heading, and possibly earlier text, was not visible in the source screenshot. -->
