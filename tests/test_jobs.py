# /// script
# requires-python = ">=3.12"
# dependencies = ["openhands-sdk==1.69.0", "openhands-tools==1.69.0"]
# ///
"""Exercise the launcher and SDK against an isolated loopback model endpoint."""

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from datetime import UTC, datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

from openhands.sdk import LLM, LLMProfileStore

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from adapter import jobs
from adapter.roles import Roles, state_dir


class Endpoint(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.times.append(datetime.now(UTC))
        self.server.requests.append(data["messages"])
        self.server.gate.wait(timeout=15)
        message = {"role": "assistant", "content": "Fixture complete"}
        if self.server.tool_first and len(self.server.requests) == 1:
            message = {
                "role": "assistant",
                "content": None,
                "tool_calls": [
                    {
                        "id": "call_one",
                        "type": "function",
                        "function": {
                            "name": "task_tracker",
                            "arguments": json.dumps(
                                {"command": "view", "task_list": []}
                            ),
                        },
                    }
                ],
            }
        body = json.dumps(
            {
                "id": "chatcmpl-1",
                "object": "chat.completion",
                "created": 1,
                "model": "gpt-4o",
                "choices": [
                    {
                        "index": 0,
                        "message": message,
                        "finish_reason": "tool_calls"
                        if "tool_calls" in message
                        else "stop",
                    }
                ],
                "usage": {
                    "prompt_tokens": 12,
                    "completion_tokens": 2,
                    "total_tokens": 14,
                },
            }
        ).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


class JobTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        self.workspace = self.home / "project"
        self.workspace.mkdir()
        self.enterContext(
            patch.dict(
                os.environ,
                {
                    "OH_PERSISTENCE_DIR": str(self.home / ".openhands"),
                    "HOME": str(self.home),
                    "OPENAI_API_KEY": "local-fixture",
                    "OPENHANDS_SUPPRESS_BANNER": "1",
                    "LITELLM_LOCAL_MODEL_COST_MAP": "True",
                },
            )
        )
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Endpoint)
        self.server.requests = []
        self.server.times = []
        self.server.tool_first = False
        self.server.gate = threading.Event()
        self.server.gate.set()
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)
        llm = LLM(
            usage_id="fixture",
            model="openai/gpt-4o",
            stream=False,
            base_url=f"http://127.0.0.1:{self.server.server_port}/v1",
            api_mode="chat",
            num_retries=0,
        )
        LLMProfileStore(base_dir=self.home / ".openhands/profiles").save("fixture", llm)
        self.enterContext(
            patch(
                "adapter.roles.LLMProfileStore",
                return_value=LLMProfileStore(
                    base_dir=self.home / ".openhands/profiles"
                ),
            )
        )
        Roles("fixture").save(self.workspace)

    def cli(self, *arguments):
        proc = subprocess.run(
            [
                sys.executable,
                str(ROOT / "tools/pstack.py"),
                "--workspace",
                str(self.workspace),
                *arguments,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=50,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr[-1300:])
        return proc.stdout

    def wait(self, session, expected):
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            row = jobs.status(self.workspace, session)[0]
            if row["status"] == expected:
                return
            if row["status"] in ("failed", "interrupted"):
                break
            time.sleep(0.1)
        self.fail(f"{row}: {Path(row['output']).read_text()[-1600:]}")

    def test_background_then_resume(self):
        self.cli("run", "--background", "first marker")
        session = jobs.status(self.workspace)[0]["id"]
        self.wait(session, "finished")
        self.cli("resume", session, "second marker", "--background")
        self.wait(session, "finished")
        latest = json.dumps(self.server.requests[-1])
        self.assertIn("first marker", latest)
        self.assertIn("second marker", latest)
        self.assertEqual(latest.count("first marker"), 1)

    def test_schedule_preview_cancel_and_dispatch(self):
        future = (datetime.now(UTC) + timedelta(minutes=5)).isoformat()
        preview = self.cli("schedule", "--at", future, "scheduled marker")
        self.assertIn("Preview only", preview)
        self.assertEqual(jobs.status(self.workspace), [])
        self.cli("schedule", "--at", future, "--save", "cancelled marker")
        session = jobs.status(self.workspace)[0]["id"]
        self.assertEqual(jobs.status(self.workspace, session)[0]["status"], "scheduled")
        jobs.stop(self.workspace, session, "cancel")
        self.wait(session, "cancelled")
        self.assertFalse(self.server.requests)
        target = datetime.now(UTC) + timedelta(seconds=12)
        self.cli("schedule", "--at", target.isoformat(), "--save", "scheduled marker")
        new = jobs.status(self.workspace)[0]["id"]
        self.wait(new, "finished")
        self.assertGreaterEqual(self.server.times[0], target)
        self.assertEqual(len(self.server.requests), 1)
        self.assertIn("scheduled marker", json.dumps(self.server.requests))
        self.assertNotIn("cancelled marker", json.dumps(self.server.requests))

    def test_pause_and_continue(self):
        self.server.tool_first = True
        self.server.gate.clear()
        self.cli("run", "--background", "pause marker")
        session = jobs.status(self.workspace)[0]["id"]
        deadline = time.monotonic() + 30
        while not self.server.requests and time.monotonic() < deadline:
            time.sleep(0.1)
        try:
            self.assertTrue(self.server.requests)
            with (
                self.assertRaises(RuntimeError),
                jobs.lock(state_dir(self.workspace) / "workspace.lock"),
            ):
                pass
            jobs.stop(self.workspace, session, "pause")
            time.sleep(0.6)
        finally:
            self.server.gate.set()
        self.wait(session, "paused")
        self.cli("resume", session, "--background")
        self.wait(session, "finished")
        self.assertEqual(json.dumps(self.server.requests[-1]).count("pause marker"), 1)
        self.assertGreaterEqual(len(self.server.requests), 2)

    def test_changed_roles_and_busy_workspace_do_not_dispatch(self):
        folder = jobs.job_dir(self.workspace, "f" * 32)
        folder.mkdir(parents=True)
        record = {
            "id": folder.name,
            "workspace": str(self.workspace),
            "roles": {"primary": "fixture"},
            "resume": False,
            "at": None,
            "task": None,
            "delegate": False,
        }
        jobs.save(folder, record, "starting")
        with (
            jobs.lock(state_dir(self.workspace) / "workspace.lock"),
            self.assertRaisesRegex(RuntimeError, "Already running"),
        ):
            jobs.execute(self.workspace, folder, self.fail)
        self.assertEqual(jobs.read(folder, self.workspace)["status"], "failed")
        Roles("fixture", worker="fixture").save(self.workspace)
        with self.assertRaisesRegex(ValueError, "selection changed"):
            jobs.execute(self.workspace, folder, self.fail)
        self.assertFalse(self.server.requests)

    def test_dates_and_orphan_detection(self):
        for value in ("2000-01-01T01:00:00Z", "2090-01-01T12:00"):
            with self.assertRaises(ValueError):
                jobs.due_time(value)
        folder = jobs.job_dir(self.workspace, "a" * 32)
        folder.mkdir(parents=True)
        record = {
            "id": folder.name,
            "workspace": str(self.workspace),
            "delegate": False,
            "task": None,
            "at": None,
        }
        jobs.save(folder, record, "running")
        self.assertEqual(jobs.status(self.workspace)[0]["status"], "interrupted")
        with self.assertRaises(ValueError):
            jobs.read(folder, self.home)
        with self.assertRaises(ValueError):
            jobs.check_resume(self.workspace, record, "hello")


if __name__ == "__main__":
    unittest.main()
