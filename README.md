# agent-setup

A test repo for trying different agent skills with OpenCode, Pi, Claude Code, and Antigravity. Includes third-party skills with local edits. Expect rough edges.

Run `./install.sh` to install skills for all four tools (use `--dry-run` to preview).
Antigravity skills go to `~/.gemini/config/skills`; subagents and global instructions
are not installed for Antigravity. For a project-only install, use
`python3 scripts/port.py --source . --project /path/to/project --target antigravity`
(skills go to `.agents/skills`). See [Antigravity skill locations](https://antigravity.google/docs/skills/).

- [Setup and development](docs/setup.md)
- [Upstream sources, credits, and licenses](THIRD_PARTY.md)
