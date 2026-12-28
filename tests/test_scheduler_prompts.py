"""Scratch checks for Copilot and scheduler prompt wiring; never starts agents."""
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts/scheduler"
OLD = ROOT / "prompts/mission-control"  # where links pointed before the rename


class SchedulerPromptTests(unittest.TestCase):
    def run_links(self, home, action="link_file", dry=0):
        source = (ROOT / "install.sh").read_text()
        functions = source[source.index("say() {"):source.index("if ((uninstall)); then")]
        script = 'set -euo pipefail\nREPO=$1\ndry=$2\n' + functions
        script += '\nfor l in "${LINKS[@]}"; do\n'
        script += '[[ $l == prompts/scheduler* ]] || continue\n'
        script += action + ' "${l%%|*}" "${l#*|}"\ndone\n'
        return subprocess.run(
            ["bash", "-c", script, "test", str(ROOT), str(dry)],
            env=dict(os.environ, HOME=str(home)), capture_output=True, text=True, check=True,
        )

    def test_links_idempotence_and_uninstall(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.run_links(tmp)
            base = Path(tmp) / ".pi/agent/prompts"
            for name in ("copilot.md", "scheduler.md"):
                self.assertEqual((base / name).resolve(), PROMPTS / name)
            self.assertEqual({p.name for p in base.glob("*.md")}, {"copilot.md", "scheduler.md"})
            self.assertTrue((base / "scheduler/WORKTREES.md").is_file())
            self.assertEqual(self.run_links(tmp).stdout, "")
            (base / "personal.md").write_text("leave me")
            self.run_links(tmp, "unlink_file")
            self.assertEqual(list(base.iterdir()), [base / "personal.md"])

    def test_dry_run_writes_nothing(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.run_links(tmp, dry=1)
            self.assertEqual(list(Path(tmp).iterdir()), [])

    def test_preserves_unmanaged_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / ".pi/agent/prompts"
            base.mkdir(parents=True)
            target = base / "copilot.md"
            target.write_text("user-owned")
            self.run_links(tmp)
            self.assertFalse(target.is_symlink())
            self.assertEqual(target.read_text(), "user-owned")
            self.run_links(tmp, "unlink_file")
            self.assertEqual(target.read_text(), "user-owned")

    def test_installer_retires_only_managed_aliases(self):
        for flags in ([], ["--uninstall"]):
            with self.subTest(flags=flags), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp) / ".pi/agent/prompts"
                base.mkdir(parents=True)
                for name, source in (("lead", "mission"), ("firstmate", "mission"), ("captain", "captain"),
                                     ("mission", "mission")):
                    (base / f"{name}.md").symlink_to(OLD / f"{source}.md")
                (base / "mission-control").symlink_to(OLD)
                (base / "scheduler.md").symlink_to(OLD / "scheduler.md")
                env = dict(os.environ, HOME=tmp, XDG_CONFIG_HOME=str(Path(tmp) / ".config"))
                args = ["bash", str(ROOT / "install.sh"), "--no-herdr", *flags]
                preview = subprocess.check_output([*args, "--dry-run"], env=env, text=True)
                for name in ("lead", "firstmate", "captain", "mission"):
                    self.assertIn(f"rm    {base / (name + '.md')}", preview)
                    self.assertTrue((base / f"{name}.md").is_symlink())
                (base / "lead.md").unlink()
                (base / "lead.md").write_text("personal prompt")
                (base / "firstmate.md").unlink()
                (base / "firstmate.md").symlink_to(base / "personal.md")
                subprocess.run(args, env=env, capture_output=True, text=True, check=True)
                self.assertEqual((base / "lead.md").read_text(), "personal prompt")
                self.assertEqual((base / "firstmate.md").readlink(), base / "personal.md")
                self.assertFalse((base / "captain.md").is_symlink())
                self.assertFalse((base / "captain.md").exists())
                self.assertFalse((base / "mission.md").is_symlink())
                self.assertFalse((base / "mission-control").is_symlink())
                if not flags:
                    self.assertEqual((base / "scheduler.md").readlink(), PROMPTS / "scheduler.md")

    def test_project_identity_in_launch(self):
        mission = (PROMPTS / "copilot.md").read_text()
        recipe = next(b for b in re.findall(r"```bash\n(.*?)\n```", mission, re.S) if "scheduler \"$project_id\"" in b)
        with tempfile.TemporaryDirectory() as tmp:
            self.run_links(tmp)
            stubs = Path(tmp) / "bin"
            stubs.mkdir()
            for name in ("hc", "claude"):
                (stubs / name).write_text('#!/bin/sh\nprintf "%s\\0" "$@"\n')
                (stubs / name).chmod(0o755)
            captures = []
            for project in ("secret", "jenktui"):
                result = subprocess.run(
                    ["bash", "-eu", "-c", recipe], cwd=tmp,
                    env=dict(os.environ, HOME=tmp, XDG_STATE_HOME=tmp + "/state",
                             PATH=f"{stubs}:{os.environ['PATH']}", project_id=project,
                             harness="claude", scheduler_dir=tmp,
                             order="Read-only investigation; no dispatch"),
                    capture_output=True, check=True,
                )
                args = result.stdout.decode().split("\0")[:-1]
                self.assertEqual(args[:2], ["run", "--bg"])
                self.assertNotIn("--wait", args)
                self.assertEqual(args[args.index("scheduler") + 1], project)
                self.assertEqual(args[args.index("--harness") + 1], "claude")
                self.assertIn("Read-only investigation; no dispatch", args)
                captures.append(args[args.index("--name") + 1])
            self.assertNotEqual(*captures)

    def test_scheduler_worker_recipe(self):
        text = (PROMPTS / "scheduler.md").read_text()
        recipe = next(b for b in re.findall(r"```bash\n(.*?)\n```", text, re.S) if "worker" in b)
        with tempfile.TemporaryDirectory() as tmp:
            self.run_links(tmp)
            stubs = Path(tmp) / "bin"
            stubs.mkdir()
            for name in ("hc", "agy"):
                (stubs / name).write_text('#!/bin/sh\nprintf "%s\\0" "$@"\n')
                (stubs / name).chmod(0o755)
            out = subprocess.run(
                ["bash", "-eu", "-c", recipe], capture_output=True, check=True,
                env=dict(os.environ, HOME=tmp, PATH=f"{stubs}:{os.environ['PATH']}", worktree=tmp,
                         worker="coder-bug26", brief="Fix it", harness="agy")).stdout
        args = out.decode().split("\0")[:-1]
        self.assertEqual(args[args.index("--name") + 1], "coder-bug26")
        self.assertEqual(args[-3:-1], ["agy", "-i"])
        self.assertTrue(args[-1].startswith("Fix it"))

    def test_context_check_command_resolves_and_compact_is_typed(self):
        mission = (PROMPTS / "copilot.md").read_text()
        check = next(b for b in re.findall(r"```bash\n(.*?)\n```", mission, re.S) if "--context" in b)
        with tempfile.TemporaryDirectory() as tmp:
            self.run_links(tmp)
            session = Path(tmp) / "s.jsonl"
            session.write_text('{"type":"session","id":"x"}\n')
            out = subprocess.run(["bash", "-eu", "-c", check], capture_output=True, text=True, check=True,
                                 env=dict(os.environ, HOME=tmp, scheduler_session=str(session))).stdout
        self.assertIn("context_tokens=unknown", out)
        self.assertIn('hc keys "$scheduler_id" / c o m p a c t enter', mission)
        self.assertNotRegex(mission, r"hc send [^\n]*/compact")

    def test_linear_maps_every_ticket_status(self):
        def statuses(name):
            section = (ROOT / "skills/ticket-manager" / name).read_text().split("## Statuses")[1]
            return [line.split("`")[1] for line in section.split("\n## ")[0].splitlines()
                    if line.startswith("| `")]
        self.assertEqual(len(statuses("SKILL.md")), 7)
        self.assertEqual(statuses("LINEAR.md"), statuses("SKILL.md"))

    def test_scheduler_plans_incremental_commits(self):
        section = (PROMPTS / "scheduler.md").read_text().split("## Incremental commits")[1].split("\n## ")[0]
        self.assertIn("one commit per step", section)
        self.assertIn("Every commit names its ticket", section)
        self.assertIn("A small ticket may still be a single commit", section)
        self.assertIn("no permission to push, merge or widen the scope", section)

    def test_clean_new_task_gets_a_fresh_scheduler(self):
        section = (PROMPTS / "copilot.md").read_text().split("## Check the scheduler's context")[1].split("\n## ")[0]
        self.assertIn("**Clean new task:** fresh start, even below the limit", section)
        self.assertIn("If you cannot tell, treat it as a continuation", section)
        self.assertIn("or its workers still running:** do neither", section)
        self.assertIn("SAFE TO REPLACE", section)

    def test_scheduler_covers_every_ticket_status(self):
        skill = (ROOT / "skills/ticket-manager/SKILL.md").read_text()
        statuses = re.findall(r"^\| `([a-z-]+)` \|", skill.split("## Statuses")[1].split("##")[0], re.M)
        section = (PROMPTS / "scheduler.md").read_text().split("## Ticket states")[1].split("\n## ")[0]
        self.assertEqual(len(statuses), 7)
        for status in statuses:
            self.assertIn(f"`{status}`", section)

    def test_references_and_worktree_rules(self):
        for name in ("copilot.md", "scheduler.md"):
            text = (PROMPTS / name).read_text()
            for target in re.findall(r"~/.pi/agent/prompts/scheduler/([A-Z]+\.md)", text):
                self.assertTrue((PROMPTS / target).is_file())
        policy = (PROMPTS / "WORKTREES.md").read_text()
        self.assertIn("A worktree belongs to an isolated change, not a worker", policy)
        self.assertIn("The coder implements, the reviewer reviews, the tester tests", policy)
        self.assertIn("Finishing a task does not delete its worktree", policy)
        self.assertIn("Separate worktree and branch", policy)


class ScopeWordingTests(unittest.TestCase):
    def test_nothing_says_one_pair_or_scheduler_per_project(self):
        stale = re.compile(r"one pair per active project|features do not get extra schedulers|"
                           r"one scheduler per project|project's (existing )?scheduler|"
                           r"manage one project's", re.I)
        found = [f"{path.relative_to(ROOT)}: {match[0]}"
                 for pattern in ("prompts/**/*.md", "skills/ticket-manager/*.md", "docs/setup.md")
                 for path in ROOT.glob(pattern)
                 for match in stale.finditer(path.read_text())]
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
