# Set up a project's tickets and board

For projects with `tracker: obsidian`. A Linear project is set up through [`LINEAR.md`](LINEAR.md).

The result: a project note with its own kanban board, one feature note per group of work, tickets carrying their feature's coloured tag, and one filtered board per tag. `groovy-language-server` (prefix `GLS`) is the worked example: copy its shape.

Skip any step whose result already exists. Paths are relative to the vault root; `obsidian vault=control-plane vault info=path` prints it.

## 1. Agree the setup

Read `Tickets.base`, the project's sources (an issue folder, a plan, a handover) and its ledger if it has one. Then ask the user once, with a recommendation for each:

- **Project** (new projects only): note name, unused prefix, repositories in scope, default branch.
- **Features and tags**: how the tickets group, and each feature's branch, base and tag. A tag is one short lowercase-hyphen word, such as `jenkins`.
- **Tickets**: the breakdown. Existing tickets the user asked to move are already approved; carry them over as written.

Done when the user has answered every point that applies.

## 2. Register the project

1. Create `Projects/<project>.md` from `Templates/Project.md`. Fill in the frontmatter (keep `tracker: obsidian`), repositories, checks and boundaries from the repository itself. `ledger` is the project's existing queue, otherwise `Execution/<project>/queue.md` in the vault.
2. In `Tickets.base`, duplicate the `Groovy Language Server` view, then change its name and its `project ==` filter.
3. Embed that view in the project note in place of `VIEW NAME`, and add the project to the links at the top of `Dashboard.md`.

Done when `base:views path=Tickets.base` lists the new view.

## 3. Create features and tickets

Create the features first, then follow "Publish tickets" in `OBSIDIAN.md`. Set `tags` on the feature note and the same tag on each of its tickets:

```sh
obsidian vault=control-plane property:set path=Tickets/GLS-018.md name=tags type=list value=jenkins
```

When importing existing tickets:

- Import only the open ones. Keep their numbers if the project's IDs are free, so ticket 08 becomes `GLS-008`.
- Check the real state in branches, worktrees, reports and live workers; status lines in old files go stale. Finished but not verified is `review`, with evidence attributed to its source and marked as not rerun. A stopped worker is `blocked`, with the location of its partial work.
- Link each ticket to its source and add an Activity line for the import. Leave the source files in place and tell the user they are now outdated.
- For more than a few tickets, generate the notes with a script that stops at the first output other than `Created: <path>`.

Done when every open source ticket has a note whose criteria match the original, and every `depends_on` ID exists.

## 4. Colour the tags

The boards show tags through the `tag_pills` formula in `Tickets.base`, because Obsidian's own tag pills carry no tag name for CSS to match. A new tag needs only one line at the end of `.obsidian/snippets/control-plane.css`, in a colour no other tag uses:

```css
.ticket-tag.tag-jenkins { --tag-rgb: var(--color-orange-rgb); }
```

Reload it with `snippet:disable name=control-plane`, then `snippet:enable name=control-plane`.

## 5. Add a filtered board per tag

Bases has no clickable tag filter, so each tag gets a saved view. Directly after the project's view in `Tickets.base`, add a copy named `<Project view> - <Tag>` with one more filter:

```yaml
        - file.hasTag("jenkins")
```

Obsidian also writes to this file, so re-read it just before editing and change only the lines you need.

## 6. Verify

- Run `base:query path=Tickets.base view="<view>" format=json` for the project view and each tag view, and compare the ticket IDs in `path` with the expected list. Kanban results have no `ID` field.
- Look at the board if the user is not working in Obsidian: `open path=Projects/<project>.md newtab`, then `dev:screenshot path=<absolute file>`. Otherwise leave their window alone and say the look was not checked.

Done when every view returns exactly its tickets. Report the features, tags, statuses, what was left in place, and what needs the user's decision.
