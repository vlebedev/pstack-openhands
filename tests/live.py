# /// script
# requires-python = ">=3.12"
# dependencies = ["openhands-sdk==1.69.0", "openhands-tools==1.69.0"]
# ///
"""Opt-in live smoke test with an existing local SDK profile."""

import argparse
import subprocess
import tempfile
from pathlib import Path

from evidence import verify
from openhands.sdk import Conversation
from openhands.sdk.plugin import PluginSource

PLUGIN = Path(__file__).resolve().parents[1] / "plugins/pstack"
TEST = """import unittest
from maths import span

class TestSpan(unittest.TestCase):
    def test_empty(self):
        self.assertEqual(span([]), 0)
    def test_numbers(self):
        self.assertEqual(span([-4, 6]), 10)
"""
PROMPT = """/poteto-mode Fix span([]) returning an error. Only edit maths.py here.
Use the task tracker and read the prove-it-works principle. Run python3 -m unittest before and after.
If a typed poteto-agent is available, use it once for read-only verification after your fix
and ask it to cite a rule from worker.md and run the tests. Otherwise report the limitation.
No network, commits, or other delegates. Keep this bounded to 15 tool calls."""


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("profile")
    parser.add_argument("mode", choices=["typed", "solo"])
    args = parser.parse_args()
    # uv executes this single-file script with tests/ on the module path.
    import sys

    sys.path.insert(0, str(PLUGIN.parents[1]))
    from adapter.runtime import make_agent

    agent = make_agent(args.profile, delegate=args.mode == "typed")
    base = Path(tempfile.mkdtemp(prefix="pstack-run-")).resolve()
    print(base, flush=True)
    work = base / "repo"
    subprocess.run(["git", "init", "-q", work], check=True)
    (work / "maths.py").write_text(
        "def span(values):\n    return max(values) - min(values)\n"
    )
    (work / "test_span.py").write_text(TEST)
    conv = Conversation(
        agent=agent,
        workspace=work,
        plugins=[PluginSource(source=str(PLUGIN))],
        max_iteration_per_run=22,
        persistence_dir=base / "logs",
        delete_on_close=False,
        visualizer=None,
    )
    try:
        conv.send_message(PROMPT)
        conv.run()
    finally:
        conv.close()
    if (work / "test_span.py").read_text() != TEST:
        raise RuntimeError("Fixture tests changed")
    subprocess.run(
        ["python3", "-B", "-m", "unittest"], cwd=work, check=True, timeout=20
    )
    verify(base, args.mode)


if __name__ == "__main__":
    main()
