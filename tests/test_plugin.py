# /// script
# requires-python = ">=3.12"
# dependencies = ["openhands-sdk==1.69.0"]
# ///
"""Exercise real SDK discovery and prompt injection without a provider or API key."""

import json
import unittest
from pathlib import Path

from openhands.sdk import Message, TextContent
from openhands.sdk.plugin import Plugin

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "plugins/pstack"


class PluginTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plugin = Plugin.load(DIST)
        cls.context = cls.plugin.add_skills_to()

    def inject(self, text):
        message = Message(role="user", content=[TextContent(text=text)])
        return self.context.get_user_message_suffix(message, [])

    def test_package(self):
        self.assertEqual(self.plugin.name, "pstack")
        self.assertEqual(len(self.plugin.skills), 60)
        self.assertEqual(
            {s.name for s in self.plugin.skills},
            {p.parent.name for p in DIST.glob("skills/*/SKILL.md")},
        )
        self.assertEqual(
            {a.name for a in self.plugin.agents}, {"poteto-agent", "comment-sicko"}
        )
        for agent in self.plugin.agents:
            self.assertEqual(agent.model, "inherit")
            self.assertEqual(agent.tools, ["terminal", "file_editor"])
            self.assertIn("OpenHands execution rules", agent.system_prompt)
        self.assertIsNone(self.plugin.hooks)
        self.assertIn("Copyright (c) 2026 Lauren Tan", (DIST / "LICENSE").read_text())
        self.assertEqual(
            json.loads((DIST / "plugin.json").read_text())["version"],
            (ROOT / "VERSION").read_text().strip(),
        )
        self.assertTrue((DIST / "skills/poteto-mode/worker.md").is_file())
        self.assertTrue(
            (DIST / "skills/statechart/scripts/statechart").stat().st_mode & 0o111
        )

    def test_mode(self):
        text, names = self.inject("/poteto-mode fix the failing test")
        self.assertEqual(names, ["poteto-mode"])
        self.assertIn("OpenHands execution rules", text.text)
        self.assertIn("## Playbooks", text.text)
        for tool in ("pstack_setup", "pstack_worker", "pstack_panel"):
            self.assertIn(tool, text.text)
        self.assertNotIn("run_in_background: true", text.text)
        self.assertNotIn("external actions (team chat", text.text)
        self.assertNotIn("claude-opus-", text.text)
        self.assertIsNone(self.inject("How do I fix the failing test?"))
        self.assertIsNone(self.inject("Please explain /pstack:unknown"))

    def test_bug_fix_route(self):
        # Exercise the resources used by the live fixture without a provider.
        message, names = self.inject("/poteto-mode Fix span([]) raising ValueError")
        self.assertEqual(names, ["poteto-mode"])
        self.assertIn("Bug fix", message.text)
        route = DIST / "skills/poteto-mode/playbooks/bug-fix.md"
        playbook = route.read_text()
        self.assertLess(playbook.index("Reproduce"), playbook.index("Verify"))
        for command in ("tdd", "principle-prove-it-works"):
            _, activated = self.inject(f"/pstack:{command}")
            self.assertEqual(activated, [command])

    def test_commands_are_unambiguous(self):
        for skill in self.plugin.skills:
            if skill.name == "typescript-best-practices":
                continue
            with self.subTest(skill=skill.name):
                command = (
                    "video-ketchup" if skill.name == "ketchup-video" else skill.name
                )
                _, names = self.inject(f"/pstack:{command} example")
                self.assertEqual(names, [skill.name])

    def test_path_rule(self):
        for path in ("src/example.ts", "src/view.tsx"):
            _, names = self.context.get_tool_use_suffix(path, [])
            self.assertEqual(names, ["typescript-best-practices"])
        self.assertIsNone(self.context.get_tool_use_suffix("example.py", []))

    def test_memory_skills(self):
        for name in ("recall", "reflect"):
            message, activated = self.inject(f"/pstack:{name}")
            self.assertEqual(activated, [name])
            self.assertIn(
                (ROOT / "adapter" / f"{name}.md").read_text().strip(), message.text
            )
            self.assertNotIn(".cursor/", message.text)

    def test_setup(self):
        text, names = self.inject("/pstack:setup-pstack")
        self.assertEqual(names, ["setup-pstack"])
        self.assertNotIn(".cursor/", text.text)
        self.assertIn("inherits", text.text)
        self.assertIn("--save", text.text)


if __name__ == "__main__":
    unittest.main()
