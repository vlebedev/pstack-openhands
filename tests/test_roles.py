# /// script
# requires-python = ">=3.12"
# dependencies = ["openhands-sdk==1.69.0", "openhands-tools==1.69.0"]
# ///
"""Exercise role routing and history boundaries without live provider calls."""

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from openhands.sdk import Message, TextContent

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adapter.history import transcript
from adapter.roles import Roles, panel, probe_tools, state_dir
from tools import pstack


class WorkspaceTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.project = self.root / "repo"
        self.project.mkdir()
        self.enterContext(patch.object(Path, "home", return_value=self.root))
        self.enterContext(
            patch(
                "adapter.roles.LLMProfileStore.list", return_value=["a.json", "b.json"]
            )
        )

    def test_worker_receives_selected_profile(self):
        with (
            patch.object(pstack, "register_agent") as register,
            patch.object(
                pstack, "agent_definition_to_factory", return_value=lambda model: model
            ),
            patch.object(
                pstack, "load_model", side_effect=lambda name: f"model-{name}"
            ),
        ):
            pstack.register_worker("b")
            name, factory, definition = register.call_args.args
            self.assertEqual(name, "poteto-agent")
            self.assertEqual(factory("model-a"), "model-b")
            self.assertIn("terminal", definition.tools)

    def test_selection_is_opt_in(self):
        args = SimpleNamespace(
            primary="a", worker="b", reviewer=["b", "a"], save=False, probe=False
        )
        with patch("tools.pstack.load_model"), patch("builtins.print"):
            pstack.setup(args, self.project)
            self.assertFalse(state_dir(self.project).exists())
            args.save = True
            pstack.setup(args, self.project)
        self.assertEqual(Roles.read(self.project), Roles("a", "b", ("b", "a")))
        self.assertEqual(
            (state_dir(self.project) / "roles.json").stat().st_mode & 0o077, 0
        )
        with self.assertRaises(ValueError):
            Roles.read(self.root)
        with self.assertRaises(ValueError):
            Roles("unknown").save(self.project)
        self.assertEqual(Roles.read(self.project).primary, "a")

    def test_panel_isolation_and_model_count(self):
        inputs = []

        def generate(*, messages, tools, store):
            self.assertEqual(tools, [])
            self.assertFalse(store)
            inputs.append([m.content[0].text for m in messages])
            return SimpleNamespace(
                message=Message(
                    role="assistant", content=[TextContent(text="private verdict")]
                )
            )

        a = SimpleNamespace(model="vendor/one", generate=generate)
        b = SimpleNamespace(model="vendor/two", generate=generate)
        for models, expected in [([a, b], 2), ([a, a], 1)]:
            with patch("adapter.roles.load_model", side_effect=models):
                result = panel(Roles("a", reviewers=("a", "b")), "a sample diff")
            self.assertTrue(result["complete"])
            self.assertEqual(result["distinct_successful_model_ids"], expected)
            self.assertNotEqual(inputs[-1][0], inputs[-2][0])
            self.assertEqual(inputs[-1][1:], ["a sample diff"])
            self.assertNotIn("private verdict", str(inputs))

    def test_partial_review_is_not_a_pass(self):
        with (
            patch(
                "adapter.roles.load_model",
                side_effect=[
                    RuntimeError("sensitive detail"),
                    SimpleNamespace(model="x"),
                ],
            ),
            patch("adapter.roles.ask", return_value="ok"),
        ):
            result = panel(Roles("a", reviewers=("a", "b")), "diff")
        self.assertFalse(result["complete"])
        self.assertNotIn("sensitive detail", str(result))
        self.assertEqual(result["reviews"][1]["review"], "ok")
        with self.assertRaises(ValueError):
            panel(Roles("a"), "diff")

    def test_missing_tool_call_fails_probe(self):
        llm = SimpleNamespace(
            generate=lambda **kw: SimpleNamespace(
                message=SimpleNamespace(tool_calls=[])
            )
        )
        with self.assertRaises(ValueError):
            probe_tools(llm)

    def session(self, workspace, body, status="finished"):
        cid = uuid4()
        folder = self.root / cid.hex
        events = folder / "events"
        events.mkdir(parents=True)
        (folder / "base_state.json").write_text(
            json.dumps(
                {
                    "id": str(cid),
                    "workspace": {"working_dir": str(workspace)},
                    "execution_status": status,
                }
            )
        )
        for i, event in enumerate(
            [
                {"kind": "SystemPromptEvent", "source": "system", "prompt": "excluded"},
                {
                    "kind": "MessageEvent",
                    "source": "user",
                    "llm_message": {"content": [{"type": "text", "text": body}]},
                },
                {
                    "kind": "ObservationEvent",
                    "tool_name": "terminal",
                    "observation": {"content": ["excluded"], "exit_code": 1},
                },
                {
                    "kind": "ActionEvent",
                    "tool_name": "finish",
                    "action": {"message": "result"},
                },
            ]
        ):
            (events / f"event-{i}.json").write_text(json.dumps(event))
        return cid

    def test_history_is_scoped_and_filtered(self):
        wanted = self.session(self.project, "goal")
        other = self.session(self.root, "excluded")
        self.session(self.project, "in progress", "running")
        result = transcript(self.root, self.project)
        self.assertEqual(result["session"], wanted.hex)
        self.assertEqual(
            result["history"], "user: goal\nterminal exit 1\nagent: result"
        )
        self.assertEqual(transcript(self.root, self.project, str(wanted)), result)
        with self.assertRaises(ValueError):
            transcript(self.root, self.project, other.hex)

    def test_history_bounds_and_symlinks(self):
        cid = self.session(self.project, "x" * 2000 + "excluded")
        events = self.root / cid.hex / "events"
        (events / "event-4.json").symlink_to(events / "event-3.json")
        data = transcript(self.root, self.project)["history"]
        self.assertNotIn("excluded", data)
        self.assertEqual(data.count("agent: result"), 1)


if __name__ == "__main__":
    unittest.main()
