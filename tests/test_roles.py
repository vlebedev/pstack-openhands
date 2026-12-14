# /// script
# requires-python = ">=3.12"
# dependencies = ["openhands-sdk==1.69.0", "openhands-tools==1.69.0"]
# ///
"""Exercise role routing and history boundaries without live provider calls."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from openhands.sdk import LLM, LLMProfileStore, Message, TextContent
from openhands.sdk.utils.cipher import Cipher
from openhands.sdk.utils.pydantic_secrets import SecretDecryptionError

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from adapter.history import transcript
from adapter.presets import MAXIMUM_RIGOR, check_profile
from adapter.roles import Roles, panel, probe_tools, state_dir
from adapter.runtime import load_model
from tools import pstack


class ProfileTest(unittest.TestCase):
    def setUp(self):
        self.root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, OH_SECRET_KEY=""))
        self.enterContext(
            patch("adapter.runtime.get_user_persistence_dir", return_value=self.root)
        )
        self.enterContext(
            patch(
                "openhands.sdk.llm.llm_profile_store._DEFAULT_PROFILE_DIR",
                self.root / "profiles",
            )
        )
        self.key_file = self.root / "agent-canvas" / "secret-key.txt"
        self.key_file.parent.mkdir()
        self.model = LLM(model="openai/gpt-4o", api_key="fixture-token")
        LLMProfileStore(cipher=Cipher("fixture-key")).save(
            "encrypted", self.model, include_secrets=True
        )

    def test_canvas_key_and_environment_override(self):
        self.key_file.write_text("fixture-key\n")
        self.assertEqual(load_model("encrypted").api_key, self.model.api_key)
        os.environ["OH_SECRET_KEY"] = "wrong"
        with self.assertRaises(SecretDecryptionError):
            load_model("encrypted")
        self.key_file.unlink()
        os.environ["OH_SECRET_KEY"] = "fixture-key"
        self.assertEqual(load_model("encrypted").api_key, self.model.api_key)

    def test_missing_key_blocks_ciphertext_but_allows_plain_profiles(self):
        with self.assertRaisesRegex(ValueError, "matching OpenHands"):
            load_model("encrypted")
        LLMProfileStore().save("plain", self.model, include_secrets=True)
        self.assertEqual(load_model("plain").api_key, self.model.api_key)
        self.key_file.write_text("fixture-key")
        self.assertEqual(load_model("plain").api_key, self.model.api_key)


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

    def test_maximum_rigor_mapping_and_save(self):
        roles = MAXIMUM_RIGOR
        self.assertEqual(roles.primary, "gpt-6.3-astra-medium")
        self.assertEqual(roles.worker, "gpt-6.2-sol-high")
        self.assertEqual(
            roles.routes,
            {
                "architecture": "gpt-6.3-astra-xhigh",
                "feature": "gpt-6.2-sol-high",
                "bug-fix": "gpt-6.2-sol-xhigh",
                "refactor": "gpt-6.3-astra-high",
                "performance": "gpt-6.2-sol-high",
                "mechanical": "gpt-6.2-sol-medium",
                "research": roles.primary,
                "writing": "gemini-4-neon-xhigh",
                "verify": "gemini-4-neon-xhigh",
            },
        )
        self.assertEqual(
            roles.reviewers,
            ("gpt-6.3-astra-xhigh", "claude-opus-5-5-xhigh", "gemini-4-neon-xhigh"),
        )
        with self.assertRaisesRegex(ValueError, "gemini-4-neon-xhigh"):
            roles.save(self.project)
        self.assertFalse(state_dir(self.project).exists())
        profiles = set(roles.reviewers) | roles.agent_profiles()
        self.assertEqual(len(profiles), 8)
        with patch(
            "adapter.roles.LLMProfileStore.list",
            return_value=[p + ".json" for p in profiles],
        ):
            roles.save(self.project)
            self.assertEqual(Roles.read(self.project), roles)

    def test_preset_refuses_wrong_model_or_effort(self):
        for model, effort in (
            ("openai/gpt-6.3-astra", "medium"),
            ("openai/gpt-6.2-sol", "high"),
        ):
            with self.assertRaises(ValueError):
                check_profile(
                    "gpt-6.3-astra-high",
                    SimpleNamespace(model=model, reasoning_effort=effort),
                )

    def test_typed_routes_and_explicit_task(self):
        for task in (None, "bug-fix", "verify"):
            with (
                patch.object(pstack, "register_agent") as register,
                patch.object(
                    pstack, "agent_definition_to_factory", return_value=lambda llm: llm
                ),
                patch.object(pstack, "load_model", side_effect=lambda profile: profile),
            ):
                context = pstack.configure_workers(MAXIMUM_RIGOR, task)
                workers = {
                    call.args[0]: call.args[1]("parent")
                    for call in register.call_args_list
                }
                self.assertEqual(workers["pstack-verify"], "gemini-4-neon-xhigh")
                self.assertIn("pstack-verify", context)
                verifier = next(
                    c.args[2]
                    for c in register.call_args_list
                    if c.args[0] == "pstack-verify"
                )
                self.assertEqual(verifier.tools, ["terminal"])
                if task == "verify":
                    self.assertEqual(list(workers), ["pstack-verify"])
                elif task:
                    self.assertEqual(workers["poteto-agent"], "gpt-6.2-sol-xhigh")
                    self.assertEqual(len(workers), 2)
                else:
                    for key, profile in MAXIMUM_RIGOR.routes.items():
                        self.assertEqual(workers["pstack-" + key], profile)
        with self.assertRaises(ValueError):
            pstack.configure_workers(Roles("a"), "refactor")

    def test_requested_worker_must_complete(self):
        failed = SimpleNamespace(
            tool_name="task",
            observation=SimpleNamespace(
                is_error=True, status="failed", subagent="pstack-verify"
            ),
        )
        for events in ([], [failed]):
            with self.assertRaises(RuntimeError):
                pstack.check_task_results(events, "verify")
        finished = SimpleNamespace(
            tool_name="task",
            observation=SimpleNamespace(
                is_error=False, status="completed", subagent="pstack-verify"
            ),
        )
        with patch("builtins.print"):
            pstack.check_task_results([finished], "verify")
        worker = SimpleNamespace(
            tool_name="task",
            observation=SimpleNamespace(
                is_error=False, status="completed", subagent="poteto-agent"
            ),
        )
        for events in ([finished], [worker], [worker, failed], [finished, worker]):
            with self.assertRaises(RuntimeError):
                pstack.check_task_results(events, "feature")
        with patch("builtins.print"):
            pstack.check_task_results([worker, finished], "feature")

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
