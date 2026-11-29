"""Antigravity installation uses only scratch home/project directories."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


PORT = Path(__file__).resolve().parents[1] / "scripts" / "port.py"


class AntigravityTests(unittest.TestCase):
    def test_install_lifecycle(self):
        for project in (False, True):
            with self.subTest(project=project), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                source = base / "source"
                skill = source / "skills" / "example"
                skill.mkdir(parents=True)
                (skill / "SKILL.md").write_text("---\nname: example\ndescription: Example\n---\nInstructions\n")
                agents = source / "agents"
                agents.mkdir()
                (agents / "helper.md").write_text("---\nname: helper\n---\nHelp\n")
                root = base / ".agents" if project else base / ".gemini" / "config"
                dest = root / "skills" / "example"

                def run(*args):
                    command = ["python3", str(PORT), "--target", "antigravity"]
                    if project:
                        command += ["--project", str(base)]
                    return subprocess.run(command + list(args), env={**os.environ, "HOME": str(base)},
                                          capture_output=True, text=True, check=True)

                run("--source", str(source), "--dry-run")
                self.assertFalse(root.exists())
                run("--source", str(source), "--link")
                self.assertTrue(dest.is_symlink())
                self.assertFalse((root / "agents").exists())
                self.assertTrue((root / ".cursor-plugins-port.json").exists())
                run("--uninstall")
                self.assertFalse(dest.exists())
                dest.mkdir()
                (dest / "local.txt").write_text("keep")
                run("--source", str(source))
                self.assertEqual((dest / "local.txt").read_text(), "keep")
                self.assertFalse((dest / "SKILL.md").exists())
                run("--uninstall")
                self.assertTrue(dest.exists())


if __name__ == "__main__":
    unittest.main()
