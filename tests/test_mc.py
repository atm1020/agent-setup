"""Check the mc launcher against stub harnesses; never starts agents."""
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
import unittest

ROOT = Path(__file__).resolve().parents[1]
MC = ROOT / "scripts/mc"


class LauncherTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.cache = self.tmp / "cache"
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        for name in ("pi", "claude", "copilot", "agy"):
            stub = bin_dir / name
            stub.write_text(f"#!{sys.executable}\nimport json, sys\nprint(json.dumps(sys.argv[1:]))\n")
            stub.chmod(0o755)
        self.env = dict(os.environ, PATH=f"{bin_dir}:{os.environ['PATH']}",
                        AGENT_SETUP_CACHE=str(self.cache), HOME=str(self.tmp),
                        XDG_STATE_HOME=str(self.tmp / "state"))
        self.env.pop("HC_TERMINAL_ID", None)

    def mc(self, *args):
        return subprocess.run([sys.executable, str(MC), *args], env=self.env,
                              capture_output=True, text=True, check=True).stdout

    def assert_clean(self, prompt, start):
        self.assertTrue(prompt.startswith(start), prompt[:80])
        self.assertNotIn("${@", prompt)
        self.assertNotIn("argument-hint", prompt)

    def test_pi_and_claude_append_only_the_chosen_role(self):
        for harness in ("pi", "claude"):
            for role, start in (("copilot", "I am the user."),
                                ("scheduler", "You are the scheduler")):
                with self.subTest(harness=harness, role=role):
                    args = json.loads(self.mc(role, "demo", "Say hi", "--harness", harness))
                    self.assertEqual(args.count("--append-system-prompt"), 1)
                    self.assert_clean(args[args.index("--append-system-prompt") + 1], start)
                    self.assertEqual(args[-1], "Project: demo. Say hi")

    def test_copilot_and_agy_load_generated_agent(self):
        cases = {"copilot": (".github/agents/{}.agent.md", "disable-model-invocation: true"),
                 "agy": (".agents/agents/{}.md", "subagent: false")}
        for harness, (path, manual_only) in cases.items():
            for role, identity, start in (
                    ("copilot", "Your role is Copilot", "I am the user."),
                    ("scheduler", "Your role is scheduler", "You are the scheduler")):
                with self.subTest(harness=harness, role=role):
                    args = json.loads(self.mc(role, "demo", "--harness", harness))
                    name = args[args.index("--agent") + 1]
                    self.assertEqual(name, f"mc-{role}")
                    root = Path(args[args.index("--add-dir") + 1])
                    _, header, body = (root / path.format(name)).read_text().split("---\n", 2)
                    self.assertIn(f"name: {name}\n", header)
                    self.assertIn(manual_only, header)
                    first, rest = body.split("\n\n", 1)
                    self.assertTrue(first.startswith(identity))
                    self.assert_clean(rest, start)
                    self.assertEqual(args[-2], "-i")

    def test_extra_flags_and_idle_scheduler(self):
        for harness in ("pi", "claude", "copilot", "agy"):
            args = json.loads(self.mc("scheduler", "demo", "--harness", harness, "--", "--model", "x"))
            self.assertEqual(args[args.index("--model") + 1], "x")
            self.assertIn("Stay idle", args[-1])

    def test_dry_run_writes_and_starts_nothing(self):
        out = self.mc("copilot", "demo", "--harness", "copilot", "--dry-run")
        self.assertTrue(out.startswith("copilot "))
        self.assertFalse(self.cache.exists())

    def test_project_list_and_picker(self):
        repo = self.tmp / "project folder"
        repo.mkdir()
        notes = self.tmp / "workspace/control-plane/Projects"
        notes.mkdir(parents=True)
        (notes / "demo.md").write_text(f'---\nroot: "{repo}"\n---\n')
        (self.tmp / "herd").mkdir()
        (self.tmp / "herd/AGENTS.md").write_text(
            f"| Demo | /old | main | tests | none |\n| second | {self.tmp} | main | tests | none |\n"
            "<!--\n| example | /ignore | main | tests | none |\n-->\n")
        self.assertEqual(self.mc("projects").splitlines(), [f"demo  {repo}", f"second  {self.tmp}"])
        self.assertEqual(self.mc(), self.mc("projects"))
        # Simulate an interactive terminal while using only the scratch harness.
        stub = self.tmp / "bin/pi"
        stub.write_text(f"#!{sys.executable}\nimport os, sys\nprint(os.getcwd(), sys.argv[-1])\n")
        picker = [sys.executable, "-c", "import runpy, sys; sys.stdin.isatty = sys.stdout.isatty = "
                  "lambda: True; runpy.run_path(sys.argv.pop(), run_name='__main__')", str(MC)]
        result = subprocess.run(picker, input="9\n1\n1\n1\n1\n", env=self.env,
                                capture_output=True, text=True, check=True)
        self.assertIn("Choose a listed number", result.stdout)
        self.assertIn(f"{repo} Project: demo.", result.stdout)
        result = subprocess.run(picker, input="q\n", env=self.env, capture_output=True, text=True, check=True)
        self.assertNotIn("Project:", result.stdout)

    def start(self, *args):
        """A live mc session: it is running once the stub harness has printed."""
        (self.tmp / "bin/pi").write_text("#!/bin/sh\necho up\nexec sleep 30\n")
        proc = subprocess.Popen([sys.executable, str(MC), *args], env=self.env,
                                stdout=subprocess.PIPE, text=True)
        self.addCleanup(proc.stdout.close)
        self.addCleanup(proc.wait)
        self.addCleanup(proc.kill)
        self.assertEqual(proc.stdout.readline(), "up\n")
        return proc

    def refused(self, *args):
        result = subprocess.run([sys.executable, str(MC), *args], env=self.env,
                                capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 1, result.stdout)
        return result.stderr

    def test_project_wide_session_blocks_feature_sessions_and_duplicates(self):
        for live in ("copilot", "scheduler"):
            proc = self.start(live, "demo")
            for role in ("copilot", "scheduler"):
                with self.subTest(live=live, role=role):
                    error = self.refused(role, "Demo", "--feature", "search", "--harness", "claude")
                    self.assertIn("cannot overlap", error)
            self.assertIn(f"{live} running:", self.refused(live, "Demo", "--harness", "claude"))
            proc.kill()
            proc.wait()

    def test_background_launch_is_refused_in_an_occupied_scope(self):
        # hc is absent: a launch that got past the refusal would fail differently.
        proc = self.start("scheduler", "demo", "--feature", "search")
        self.assertIn("cannot overlap", self.refused("scheduler", "demo", "--bg"))
        self.assertIn("scheduler running:",
                      self.refused("scheduler", "demo", "--feature", "search", "--bg"))
        proc.kill()
        proc.wait()
        self.start("scheduler", "demo")
        self.assertIn("cannot overlap",
                      self.refused("scheduler", "demo", "--feature", "search", "--bg"))

    def test_old_record_without_role_or_feature_still_blocks(self):
        # The record the desktop mc writes, byte for byte in its keys.
        sleeper = subprocess.Popen(["sleep", "30"])
        self.addCleanup(sleeper.wait)
        self.addCleanup(sleeper.kill)
        started = subprocess.run(["ps", "-o", "lstart=", "-p", str(sleeper.pid)], check=True,
                                 env=dict(os.environ, LC_ALL="C", TZ="UTC"),
                                 capture_output=True, text=True).stdout.strip()
        folder = self.tmp / "state/agent-setup/schedulers"
        folder.mkdir(parents=True)
        (folder / f"{hashlib.sha256(b'demo').hexdigest()[:8]}.json").write_text(json.dumps(
            {"project": "demo", "harness": "pi", "pid": sleeper.pid, "started": started,
             "cwd": str(self.tmp), "session_id": "s", "terminal": None}))
        self.assertIn("scheduler running:", self.refused("scheduler", "demo"))
        for role in ("copilot", "scheduler"):
            self.assertIn("cannot overlap", self.refused(role, "demo", "--feature", "search"))
        self.assertIn(f"pid={sleeper.pid}", self.mc("status", "demo"))

    def test_simultaneous_overlapping_claims_leave_one_winner(self):
        (self.tmp / "bin/pi").write_text("#!/bin/sh\necho up\nexec sleep 30\n")
        folder = self.tmp / "state/agent-setup/schedulers"
        folder.mkdir(parents=True)
        scopes = ([], ["--feature", "search"], [], ["--feature", "editor"])
        # Hold the project lock so every launch reaches the claim before any can finish it.
        with open(folder / f"{hashlib.sha256(b'demo').hexdigest()[:8]}.lock", "w") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            procs = [subprocess.Popen([sys.executable, str(MC), "scheduler", "demo", *scope],
                                      env=self.env, stdout=subprocess.PIPE,
                                      stderr=subprocess.PIPE, text=True) for scope in scopes]
            for proc in procs:
                self.addCleanup(proc.communicate)
                self.addCleanup(proc.kill)
            time.sleep(1)
            self.assertEqual([proc.poll() for proc in procs], [None] * len(procs))
            self.assertEqual(list(folder.glob("*.json")), [])
        first_lines = [proc.stdout.readline() for proc in procs]
        winners = [scope for scope, line in zip(scopes, first_lines) if line == "up\n"]
        # One project-wide session alone, or the two different features together.
        self.assertIn(sorted(winners), ([[]], [["--feature", "editor"], ["--feature", "search"]]))
        self.assertEqual(len(list(folder.glob("*.json"))), len(winners))

    def test_picker_chooses_a_feature_and_status(self):
        repo = self.tmp / "repo"
        repo.mkdir()
        notes = self.tmp / "workspace/control-plane/Projects"
        notes.mkdir(parents=True)
        (notes / "demo.md").write_text(f"---\nroot: {repo}\n---\n")
        proc = self.start("scheduler", "demo", "--feature", "search")
        picker = [sys.executable, "-c", "import runpy, sys; sys.stdin.isatty = sys.stdout.isatty = "
                  "lambda: True; runpy.run_path(sys.argv.pop(), run_name='__main__')", str(MC)]

        def pick(answers):
            return subprocess.run(picker, input=answers, env=self.env, capture_output=True,
                                  text=True, check=True).stdout

        # Scheduler status, demo, the listed feature; then all features.
        for scope in ("2", "1"):
            out = pick(f"3\n1\n{scope}\n")
            self.assertIn("search  [scheduler running]", out)
            self.assertIn(f"feature=search harness=pi pid={proc.pid}", out)
        # Copilot, demo, a typed feature, Pi.
        (self.tmp / "bin/pi").write_text("#!/bin/sh\necho \"$@\"\n")
        self.assertIn("Copilot · demo / editor", pick("1\n1\n3\neditor\n1\n"))

    def test_one_live_scheduler_per_project(self):
        (self.tmp / "bin/pi").write_text("#!/bin/sh\necho up\nexec sleep 30\n")
        first = subprocess.Popen([sys.executable, str(MC), "scheduler", "Demo", "Go"],
                                 env=self.env, stdout=subprocess.PIPE, text=True)
        self.addCleanup(first.stdout.close)
        self.addCleanup(first.wait)
        self.addCleanup(first.kill)
        self.assertEqual(first.stdout.readline(), "up\n")
        self.assertIn(f"pid={first.pid}", self.mc("status", "demo"))
        self.assertIn("[scheduler running: pi]", self.mc("projects"))
        for flags in ([], ["--bg"], ["--harness", "claude"]):
            again = subprocess.run([sys.executable, str(MC), "scheduler", "demo", "Go", *flags],
                                   env=self.env, capture_output=True, text=True)
            self.assertEqual(again.returncode, 1)
            self.assertIn("scheduler running", again.stderr)
        self.mc("scheduler", "other", "Go", "--harness", "claude")
        first.kill()
        first.wait()
        self.assertNotIn("scheduler running", self.mc("projects"))
        self.mc("scheduler", "demo", "Go", "--harness", "claude")

    def test_independent_feature_pairs(self):
        (self.tmp / 'bin/pi').write_text('#!/bin/sh\necho up\nexec sleep 30\n')
        for feature in ('search', 'editor'):
            for role in ('copilot', 'scheduler'):
                command = [sys.executable, str(MC), role, 'Demo', '--feature', feature]
                proc = subprocess.Popen(command, env=self.env, stdout=subprocess.PIPE, text=True)
                self.addCleanup(proc.stdout.close)
                self.addCleanup(proc.wait)
                self.addCleanup(proc.kill)
                self.assertEqual(proc.stdout.readline(), 'up\n')
                duplicate = subprocess.run(command + ['--harness', 'claude'], env=self.env,
                                           text=True, capture_output=True)
                self.assertEqual(duplicate.returncode, 1)
                self.assertIn(f'{role} running:', duplicate.stderr)
                self.assertIn(f'pid={proc.pid}', duplicate.stderr)
        self.assertIn('[editor / copilot running: pi]', self.mc('projects'))
        self.assertEqual(self.mc('status', 'demo').count('scheduler running:'), 2)
        status = self.mc('status', 'demo', '--feature', 'search')
        self.assertIn('feature=search', status)
        self.assertNotIn('editor', status)
        mixed = subprocess.run([sys.executable, str(MC), 'copilot', 'demo', '--harness', 'claude'],
                               env=self.env, text=True, capture_output=True)
        self.assertIn('cannot overlap', mixed.stderr)
        proc.kill()
        proc.wait()
        self.mc('scheduler', 'demo', '--feature', 'editor', '--harness', 'claude')

    def test_feature_passes_through_hidden_launch(self):
        hc = self.tmp / 'bin/hc'
        hc.write_text('#!/bin/sh\nwhile [ "$1" != -- ]; do shift; done\nshift\nexec "$@"\n')
        hc.chmod(0o755)
        args = json.loads(self.mc('scheduler', 'demo', '--feature', 'search', '--bg'))
        self.assertIn('Scheduler · demo / search', args)
        self.assertIn('features/search/queue.md', args[args.index('--append-system-prompt') + 1])
        args = json.loads(self.mc('copilot', 'demo', '--feature', 'search'))
        self.assertIn('feature_id="search"', args[args.index('--append-system-prompt') + 1])
        bad = subprocess.run([sys.executable, str(MC), 'copilot', 'demo', '--feature', '../other'],
                             env=self.env, capture_output=True)
        self.assertEqual(bad.returncode, 2)

    def test_background_launch_reaches_the_harness(self):
        # A stub hc that runs what follows "--", as Core would.
        hc = self.tmp / "bin/hc"
        hc.write_text('#!/bin/sh\nwhile [ "$1" != -- ]; do echo "$1" >&2; shift; done\nshift\nexec "$@"\n')
        hc.chmod(0o755)
        for harness in ("pi", "claude", "copilot", "agy"):
            args = json.loads(self.mc("scheduler", "demo", "Do it", "--harness", harness, "--bg",
                                      "--", "--model", "x"))
            self.assertEqual(args[-1], "Project: demo. Do it")
            self.assertEqual(args[args.index("--model") + 1], "x")

    def test_workers_in_every_harness(self):
        hc = self.tmp / "bin/hc"
        hc.write_text('#!/bin/sh\nwhile [ "$1" != -- ]; do shift; done\nshift\nexec "$@"\n')
        hc.chmod(0o755)
        for harness in ("pi", "claude", "copilot", "agy"):
            with self.subTest(harness):
                args = json.loads(self.mc("worker", "coder-bug26", "Fix it", "--harness", harness))
                self.assertTrue(args[-1].startswith("Fix it\n\nWorking rules"))
                self.assertEqual("--context-cap" in args, harness == "pi")
                self.assertEqual("--autocompact" in args, harness == "claude")
                self.assertEqual("-i" in args, harness in ("copilot", "agy"))
                self.assertEqual("Coder · bug26" in args, harness != "agy")
                self.assertNotIn("--append-system-prompt", args)
                self.assertNotIn("--agent", args)
        self.assertFalse((self.tmp / "state").exists())

    def test_background_workers_report_to_launching_terminal(self):
        def launch(name, harness):
            args = shlex.split(self.mc("worker", name, "Check it", "--harness", harness, "--dry-run"))
            self.assertEqual(args[:3], ["hc", "run", "--bg"])
            self.assertNotIn("--no-notify", args)
            return args[-1]

        self.assertNotIn("hc send", launch("tester-local", "pi"))
        self.env["HC_TERMINAL_ID"] = "t1b"
        for harness in ("pi", "claude", "copilot", "agy"):
            name = f"tester-{harness}"
            brief = launch(name, harness)
            self.assertIn(f'hc send t1b "{name}:', brief)
            self.assertNotIn("--wait", brief)
        self.env["HC_TERMINAL_ID"] = "t8"
        self.assertIn("hc send t8 ", launch("tester-other", "pi"))

    def test_agy_workers_trust_only_their_worktree(self):
        root = self.tmp / ".local/share/herdr-agent-worktrees"
        tree, outside = root / "demo/atm-1", self.tmp / "herdr-agent-worktrees-other"
        for folder in (tree, outside):
            folder.mkdir(parents=True)
        (root / "demo/escape").symlink_to(outside)

        def settings(cwd, harness="agy", *extra):
            out = self.mc("worker", "coder-bug26", "Fix it", "--harness", harness, "--cwd", str(cwd),
                          "--dry-run", "--", *extra)
            args = shlex.split(out)
            return [args[i + 1] for i, a in enumerate(args) if a == "--settings"]
        self.assertEqual([json.loads(s) for s in settings(tree)],
                         [{"trustedWorkspaces": [str(tree.resolve())]}])
        for cwd in (root, outside, root / "demo/escape", tree / "../../../"):
            with self.subTest(cwd=cwd):
                self.assertEqual(settings(cwd), [])
        self.assertEqual(settings(tree, "claude"), [])
        self.assertEqual(settings(tree, "agy", "--settings", "{}"), ["{}"])

    def review(self, *args, commits=2, tools=("nvim", "herdr-app"), plugin=True):
        """Run mc review on a small repo against stub hc and herdr-app; return result, tabs, base."""
        repo = self.tmp / "repo"
        repo.mkdir()
        git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
        subprocess.run([*git, "init", "-q"], check=True)
        for number in range(commits + 1):
            subprocess.run([*git, "commit", "-q", "--allow-empty", "-m", f"step {number}"], check=True)
        base = subprocess.run([*git, "rev-parse", f"HEAD~{commits}"], check=True,
                              capture_output=True, text=True).stdout.strip()
        log = self.tmp / "calls"
        log.touch()
        # The caller t2 is hidden; its parent t1 is the visible Copilot.
        stub = f"""#!{sys.executable}
import json, sys
if sys.argv[1] == "get":
    print(json.dumps({{"t2": {{"parent": "t1", "labels": {{}}}},
                      "t1": {{"labels": {{"herdr.space": "sp1"}}}}}}[sys.argv[2]]))
else:
    open({str(log)!r}, "a").write(json.dumps(sys.argv[1:]) + "\\n")
    print(json.dumps({{"tab": "tab9", "terminal": "t9"}}))
"""
        bin_dir = self.tmp / "tools"
        bin_dir.mkdir()
        for name in ("hc", *tools):
            (bin_dir / name).write_text(stub)
            (bin_dir / name).chmod(0o755)
        (bin_dir / "git").symlink_to(shutil.which("git"))
        (self.tmp / "plugin").mkdir()
        if plugin:
            (self.tmp / "plugin/start.lua").touch()
        env = dict(self.env, PATH=str(bin_dir), HC_TERMINAL_ID="t2",
                   MC_REVIEW_PLUGIN=str(self.tmp / "plugin"))
        result = subprocess.run([sys.executable, str(MC), "review", "JT-016", "--cwd", str(repo),
                                 "--base", base, *args], env=env, capture_output=True, text=True)
        return result, [json.loads(line) for line in log.read_text().splitlines()], base

    def test_review_opens_all_commits_in_a_tab(self):
        for args, focus in (((), False), (("--bg", "--by-commit", "--side-by-side"), True)):
            with self.subTest(args):
                self.setUp()
                result, (tab,), base = self.review(*args)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(tab[:2], ["do", "tab.new"])
                self.assertEqual(tab[tab.index("--name") + 1], "review · JT-016")
                self.assertEqual(tab[tab.index("--space") + 1], "sp1")
                self.assertEqual("--focus" in tab, focus)
                command = json.loads(tab[tab.index("--argv") + 1])[-5:]
                self.assertEqual(command[:2], ["nvim", "--cmd"])
                setup = json.loads(command[2].removeprefix("let g:commit_review_open = json_decode('")
                                   .removesuffix("')"))
                self.assertEqual((setup["name"], setup["base"], setup["to"], setup["readonly"]),
                                 ("JT-016", base, "t2", True))
                self.assertEqual(setup["by_commit"], "--by-commit" in args)
                self.assertEqual(setup["side_by_side"], "--side-by-side" in args)
                # copilot.md tells the Copilot to recognize this opening.
                self.assertTrue(setup["intro"].startswith("Review of JT-016 by me, the user"))
                self.assertEqual(command[3:], ["-S", str(self.tmp / "plugin/start.lua")])
                self.assertIn("step 1", result.stdout)
                self.assertIn("step 2", result.stdout)

    def test_review_without_commits_or_app_opens_nothing(self):
        for options, message in (({"commits": 0}, "no commits since"),
                                 ({"plugin": False}, "the review plugin is missing"),
                                 ({"tools": ("nvim",)}, "review by hand: cd ")):
            with self.subTest(message):
                self.setUp()
                result, tabs, _ = self.review(**options)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertEqual(tabs, [])

    def test_review_needs_a_real_base(self):
        for args, message in ((["review", "JT-016"], "review needs --base"),
                              (["review", "JT-016", "--base", "nope"], "is not a commit"),
                              (["worker", "coder-x", "Fix", "--harness", "pi", "--base", "HEAD"],
                               "only review takes it")):
            with self.subTest(args):
                result = subprocess.run([sys.executable, str(MC), *args, "--cwd", str(self.tmp)],
                                        env=self.env, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)

    def test_worker_needs_role_brief_and_harness(self):
        for args in (["bug26", "Fix", "--harness", "pi"], ["coder-" + "x" * 30, "Fix", "--harness", "pi"],
                     ["coder-bug26", "--harness", "pi"], ["coder-bug26", "Fix"]):
            result = subprocess.run([sys.executable, str(MC), "worker", *args],
                                    env=self.env, capture_output=True, text=True)
            self.assertNotEqual(result.returncode, 0, args)

    def test_context_cap(self):
        def flag(args, name):
            return args[args.index(name) + 1]
        pi = json.loads(self.mc("copilot", "demo"))
        self.assertEqual(flag(pi, "--context-cap"), "100000")
        self.assertTrue(Path(flag(pi, "--extension")).is_file())
        self.assertEqual(flag(json.loads(self.mc("copilot", "demo", "--cap", "60000")), "--context-cap"), "60000")
        self.assertNotIn("--extension", json.loads(self.mc("copilot", "demo", "--cap", "0")))
        # Claude Code rejects a window under 100k, and the caller's own flag wins.
        self.assertEqual(flag(json.loads(self.mc("copilot", "demo", "--harness", "claude", "--cap", "60000")), "--autocompact"), "100000")
        self.assertEqual(flag(json.loads(self.mc("copilot", "demo", "--harness", "claude")), "--autocompact"), "133000")
        own = json.loads(self.mc("copilot", "demo", "--harness", "claude", "--", "--autocompact", "auto"))
        self.assertEqual(own.count("--autocompact"), 1)

    def test_own_session_choice_wins(self):
        self.assertIn("--session-id", json.loads(self.mc("copilot", "demo")))
        self.assertNotIn("--session-id", json.loads(self.mc("copilot", "demo", "--", "--continue")))

    def test_links_mode_installs_only_links(self):
        home = self.tmp / "home"
        home.mkdir()
        run = lambda *flags: subprocess.run(["bash", str(ROOT / "install.sh"), *flags],
                                            env=dict(self.env, HOME=str(home)),
                                            capture_output=True, text=True)
        self.assertEqual(run("--links", "--dry-run").returncode, 0)
        self.assertEqual(list(home.iterdir()), [])
        self.assertEqual(run("--links").returncode, 0)
        link = home / ".local/bin/mc"
        self.assertEqual(link.resolve(), MC)
        out = subprocess.run([str(link), "copilot", "demo", "--dry-run"], env=self.env,
                             capture_output=True, text=True, check=True).stdout
        self.assertTrue(out.startswith("pi "))
        self.assertFalse((home / ".claude/skills").exists())
        self.assertFalse((home / ".agents").exists())
        self.assertEqual(run("--links", "--uninstall").returncode, 2)


if __name__ == "__main__":
    unittest.main()
