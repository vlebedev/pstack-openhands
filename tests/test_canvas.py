# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["openhands-sdk==1.69.0", "openhands-tools==1.69.0", "mcp>=2,<3"]
# ///
"""Test the shipped Canvas integration without live provider requests."""

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client
from openhands.sdk import LLM, Message, TextContent
from openhands.sdk.event import ActionEvent, MessageEvent
from openhands.sdk.plugin import Plugin
from openhands.sdk.tool.builtins.finish import FinishAction

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "plugins/pstack"
sys.path.insert(0, str(ROOT))
from adapter import canvas


class ProtocolTests(unittest.IsolatedAsyncioTestCase):
    async def test_packaged_tools(self):
        server = Plugin.load(DIST).mcp_config["pstack"]
        self.assertEqual(server.command, "uv")
        self.assertEqual(server.args[-1], str(DIST / "dev.openhands/canvas.py"))
        with tempfile.TemporaryDirectory() as home:
            params = StdioServerParameters(
                command=sys.executable,
                args=[server.args[-1]],
                env={
                    "HOME": home,
                    "OH_PERSISTENCE_DIR": home,
                    "LITELLM_LOCAL_MODEL_COST_MAP": "True",
                },
            )
            async with (
                stdio_client(params) as (read, write),
                ClientSession(read, write) as client,
            ):
                await client.initialize()
                names = {tool.name for tool in (await client.list_tools()).tools}
                self.assertEqual(
                    names, {"pstack_setup", "pstack_worker", "pstack_panel"}
                )
                result = await client.call_tool(
                    "pstack_setup", {"workspace": home, "save": True}
                )
                self.assertFalse(result.is_error)
                data = json.loads(result.content[0].text)
                self.assertEqual(len(data["missing_profiles"]), 8)
                self.assertFalse(data["selected"])
                self.assertFalse(list(Path(home).rglob("roles.json")))


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.home = Path(self.enterContext(tempfile.TemporaryDirectory())).resolve()
        self.enterContext(patch.dict(os.environ, HOME=str(self.home)))
        self.enterContext(
            patch(
                "adapter.roles.LLMProfileStore.list",
                return_value=list(
                    set(canvas.RIGOR.routes.values()) | set(canvas.RIGOR.reviewers)
                ),
            )
        )
        self.llm = LLM(model="openai/gpt-4o", api_key="fixture")
        self.load = self.enterContext(
            patch.object(canvas, "load_model", return_value=self.llm)
        )
        self.check = self.enterContext(patch.object(canvas, "check_profile"))
        self.conv = self.enterContext(patch.object(canvas, "LocalConversation"))
        self.workspace = str(self.home)

    def test_setup_and_panel(self):
        with self.assertRaises(ValueError):
            canvas.pstack_setup(".")
        self.assertFalse(json.loads(canvas.pstack_setup(self.workspace))["selected"])
        with self.assertRaises(ValueError):
            canvas.pstack_panel(self.workspace, "test")
        self.assertTrue(
            json.loads(canvas.pstack_setup(self.workspace, True))["selected"]
        )
        with patch.object(canvas, "panel", return_value={"complete": False}) as panel:
            self.assertFalse(
                json.loads(canvas.pstack_panel(self.workspace, "test"))["complete"]
            )
            panel.assert_called_once_with(canvas.RIGOR, "test")
        self.check.side_effect = ValueError("mismatch")
        with self.assertRaises(ValueError):
            canvas.pstack_panel(self.workspace, "test")

    def test_worker_routes_and_verification_evidence(self):
        canvas.pstack_setup(self.workspace, True)
        state = self.conv.return_value.state
        state.execution_status.value = "finished"
        state.events = [
            MessageEvent(
                source="agent",
                llm_message=Message(
                    role="assistant", content=[TextContent(text="done")]
                ),
            )
        ]

        def run(task):
            return json.loads(canvas.pstack_worker(self.workspace, task, "run checks"))

        self.assertFalse(run("invalid")["completed"])
        self.assertEqual(run("feature")["profile"], "gpt-6.2-sol-high")
        state.events = [
            ActionEvent.model_construct(
                source="agent",
                tool_name="finish",
                action=FinishAction(message="finished via tool"),
            )
        ]
        self.assertEqual(run("feature")["report"], "finished via tool")
        self.assertFalse(run("verify")["completed"])
        state.events.insert(
            0,
            SimpleNamespace(
                tool_name="terminal", observation=SimpleNamespace(exit_code=1)
            ),
        )
        result = run("verify")
        self.assertEqual(result["profile"], "gemini-4-neon-xhigh")
        self.assertEqual(result["terminal_exit_codes"], [1])
        self.assertEqual(
            [t.name for t in self.conv.call_args.kwargs["agent"].tools], ["terminal"]
        )
        self.assertTrue(self.conv.call_args.kwargs["_mcp_config_from_parent"])
        self.conv.return_value.run.side_effect = RuntimeError("private")
        self.assertNotIn("private", str(run("verify")))
        self.conv.return_value.close.assert_called()


if __name__ == "__main__":
    unittest.main()
