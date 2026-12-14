# /// script
# requires-python = ">=3.12,<3.13"
# dependencies = ["openhands-sdk==1.69.0", "openhands-tools==1.69.0", "mcp>=2,<3"]
# ///
"""Plugin-local stdio tools for OpenHands Agent Canvas."""

import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

os.environ["OPENHANDS_SUPPRESS_BANNER"] = "1"
sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from mcp.server.mcpserver import MCPServer
from openhands.sdk import Agent, AgentContext, LLMProfileStore, Tool
from openhands.sdk.conversation.impl.local_conversation import LocalConversation
from openhands.sdk.conversation.response_utils import get_agent_final_response

from adapter.presets import MAXIMUM_RIGOR as RIGOR
from adapter.presets import check_profile
from adapter.roles import Roles, panel, state_dir
from adapter.runtime import load_model

server = MCPServer("pstack")
MODE = HERE.parent / "skills/poteto-mode"


def project(workspace):
    path = Path(workspace)
    if not path.is_absolute() or not path.is_dir():
        raise ValueError("Use the absolute path of the active local workspace")
    return path.resolve()


def configured(workspace):
    path = project(workspace)
    if Roles.read(path) != RIGOR:
        raise ValueError("Select Maximum Rigor for this workspace first")
    return path


@server.tool()
def pstack_setup(workspace: str, save: bool = False) -> str:
    """Inspect Maximum Rigor. Save only with explicit permission to replace this workspace's role selection."""
    path = project(workspace)
    available = {p.removesuffix(".json") for p in LLMProfileStore().list()}
    missing = sorted((RIGOR.agent_profiles() | set(RIGOR.reviewers)) - available)
    if missing:
        return json.dumps({"selected": False, "missing_profiles": missing})
    for name in RIGOR.validate():
        check_profile(name, load_model(name))
    if save:
        RIGOR.save(path)
    selected = (state_dir(path) / "roles.json").exists() and Roles.read(path) == RIGOR
    return json.dumps(dict(selected=selected, **asdict(RIGOR)))


def run_worker(path, task, brief):
    if task not in RIGOR.routes or not brief.strip():
        raise ValueError("Supply a known task and nonempty brief")
    profile = RIGOR.routes[task]
    llm = load_model(profile)
    check_profile(profile, llm)
    verify = task == "verify"
    rules = (
        "Independently inspect the actual change and rerun checks. Do not edit. Report failures and gaps."
        if verify
        else "Perform only the assigned task. Respect the supplied scope and check the result."
    )
    agent = Agent(
        llm=llm,
        tools=[Tool(name="terminal")] + ([] if verify else [Tool(name="file_editor")]),
        agent_context=AgentContext(
            system_message_suffix=f"You are the pstack {task} worker. {rules} No delegation, publishing, network or external actions. Return a concise report with observed evidence.",
            load_user_skills=False,
            load_project_skills=False,
            load_public_skills=False,
        ),
    )
    # As in SDK child tasks, keep the child's resolved MCP set empty.
    conv = LocalConversation(
        agent=agent,
        workspace=path,
        visualizer=None,
        max_iteration_per_run=32,
        _mcp_config_from_parent=True,
    )
    try:
        conv.send_message(
            f"Read {MODE / 'worker.md'} before anything else. Mode file: {MODE / 'SKILL.md'}.\n{brief}"
        )
        conv.run()
        if conv.state.execution_status.value != "finished":
            raise RuntimeError("Worker did not finish")
        events = list(conv.state.events)
        report = get_agent_final_response(events).strip()
        exits = [
            e.observation.exit_code
            for e in events
            if getattr(e, "tool_name", None) == "terminal"
            and hasattr(getattr(e, "observation", None), "exit_code")
        ]
        if not report or (verify and not exits):
            raise RuntimeError("Missing report or verification evidence")
        return {
            "task": task,
            "profile": profile,
            "model": llm.model,
            "terminal_exit_codes": exits,
            "report": report,
        }
    finally:
        conv.close()


@server.tool()
def pstack_worker(workspace: str, task: str, brief: str) -> str:
    """Delegate approved local work. Use architecture, feature, bug-fix, refactor, performance, research, mechanical, writing or verify. Include paths, limits and acceptance checks. Workers can run shell commands."""
    path = configured(workspace)
    try:
        return json.dumps(run_worker(path, task, brief))
    except Exception as exc:  # noqa: BLE001 - redact provider errors
        return json.dumps(
            {"error": type(exc).__name__, "task": task, "completed": False}
        )


@server.tool()
def pstack_panel(workspace: str, brief: str) -> str:
    """Send only a user-approved self-contained brief to three providers for tool-free review."""
    configured(workspace)
    for name in RIGOR.reviewers:
        check_profile(name, load_model(name))
    return json.dumps(panel(RIGOR, brief))


if __name__ == "__main__":
    server.run()
