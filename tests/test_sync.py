"""Offline checks for upstream comparison, review and installation."""

import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import generate
import sync


class SyncTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.output = self.root / "plugins/pstack"
        self.pin = self.root / "upstream.json"
        self.old = "a" * 40
        self.new = "b" * 40
        self.pin.write_text(json.dumps({"version": "1.0.0", "commit": self.old}))
        (self.root / "VERSION").write_text("0.1.0")
        self.enterContext(patch.object(generate, "ROOT", self.root))
        self.enterContext(patch.object(generate, "OUTPUT", self.output))
        self.enterContext(patch.object(sync, "ROOT", self.root))
        self.enterContext(patch.object(sync, "api", side_effect=self.github))
        self.fetch = self.enterContext(
            patch.object(generate, "fetch", side_effect=self.snapshot)
        )
        self.report = self.enterContext(redirect_stdout(StringIO()))
        self.same_tree = False
        subprocess.run(["git", "init", "-q", self.root], check=True)
        subprocess.run(["git", "-C", self.root, "add", "upstream.json"], check=True)
        subprocess.run(
            [
                "git",
                "-C",
                self.root,
                "-c",
                "user.name=Test",
                "-c",
                "user.email=test@example.com",
                "commit",
                "-qm",
                "pin",
            ],
            check=True,
        )

    def github(self, path):
        if path == "commits/main":
            return {"sha": self.new}
        self.assertIn(path, [f"git/trees/{self.old}", f"git/trees/{self.new}"])
        return {
            "truncated": False,
            "tree": [
                {
                    "path": "pstack",
                    "type": "tree",
                    "sha": "same" if self.same_tree else path,
                }
            ],
        }

    def snapshot(self, tmp, pin):
        src = tmp / pin["commit"]
        for name in ["skills/poteto-mode", "docs", "assets", "agents"]:
            (src / name).mkdir(parents=True)
        for name in ["LICENSE", "README.md"]:
            (src / name).write_text("upstream")
        (src / "plugin.json").write_text('{"version":"1.0.0"}')
        (src / "skills/poteto-mode/worker.md").write_text(
            "- Never call a tool\n- PR title:"
        )
        if pin["commit"] == self.new:
            (src / "docs/tools.md").write_text("Use `NewCursorTool` or .cursor/rules")
            (src / "assets/run.sh").write_text("exit 1")
        return src

    def test_unrelated_commit_skips_archives(self):
        self.same_tree = True
        sync.sync(True)
        self.fetch.assert_not_called()
        self.assertEqual(json.loads(self.pin.read_text())["commit"], self.old)

    def test_preview_then_same_version_update(self):
        sync.sync(False)
        self.assertIn("NewCursorTool", self.report.getvalue())
        self.assertIn("assets/run.sh", self.report.getvalue())
        self.assertFalse(self.output.exists())
        self.assertEqual(json.loads(self.pin.read_text())["commit"], self.old)
        sync.sync(True)
        self.assertTrue((self.output / "docs/tools.md").exists())
        self.assertEqual(json.loads(self.pin.read_text())["commit"], self.new)
        self.assertEqual(
            json.loads((self.output / "plugin.json").read_text())["version"], "0.1.0"
        )

    def test_dirty_distribution_is_preserved(self):
        self.output.mkdir(parents=True)
        local = self.output / "local.md"
        local.write_text("unfinished")
        with self.assertRaises(SystemExit):
            sync.sync(True)
        self.assertEqual(local.read_text(), "unfinished")
        self.fetch.assert_not_called()

    def test_missing_adapter_anchor_leaves_pin_intact(self):
        with (
            patch.object(
                generate, "replace_section", side_effect=ValueError("changed")
            ),
            self.assertRaisesRegex(ValueError, "changed"),
        ):
            sync.sync(True)
        self.assertFalse(self.output.exists())
        self.assertEqual(json.loads(self.pin.read_text())["commit"], self.old)

    def test_drift_includes_content_executable_mode_and_deletions(self):
        a, b = self.root / "a", self.root / "b"
        for folder in (a, b):
            folder.mkdir()
            (folder / "run").write_text("script")
            (folder / "text").write_text(folder.name)
        (a / "run").chmod(0o755)
        (b / "gone").touch()
        self.assertEqual(
            generate.differences(a, b), [Path(n) for n in ["gone", "run", "text"]]
        )


if __name__ == "__main__":
    unittest.main()
