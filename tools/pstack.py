# /// script
# requires-python = ">=3.12"
# dependencies = ["openhands-sdk==1.69.0", "openhands-tools==1.69.0"]
# ///
"""Standalone OpenHands launcher for one local workspace."""

import argparse
import json
import shlex
import sys
from pathlib import Path
from uuid import UUID

from openhands.sdk import (
    LLMProfileStore,
    agent_definition_to_factory,
    register_agent,
)
from openhands.sdk.conversation.impl.local_conversation import LocalConversation
from openhands.sdk.plugin import Plugin, PluginSource

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/pstack"
sys.path.insert(0, str(ROOT))

from adapter import jobs
from adapter.history import transcript
from adapter.presets import MAXIMUM_RIGOR, PRESETS, check_profile
from adapter.roles import Roles, ask, panel, probe_tools, state_dir
from adapter.runtime import load_model, make_agent


def setup(args, workspace):
    preset = getattr(args, "preset", None)
    if preset and (args.worker or args.reviewer or args.primary):
        raise ValueError("Use a preset or explicit role options separately")
    if not (args.primary or preset):
        if args.worker or args.reviewer or args.probe or args.save:
            raise ValueError(
                "Specify --primary or --preset to preview or save a selection"
            )
        print(
            "Available profiles",
            sorted(n.removesuffix(".json") for n in LLMProfileStore().list()),
        )
        if (state_dir(workspace) / "roles.json").exists():
            print(Roles.read(workspace))
        return
    roles = (
        PRESETS[preset]
        if preset
        else Roles(args.primary, args.worker, tuple(args.reviewer))
    )
    for profile in roles.validate():
        llm = load_model(profile)
        if preset:
            check_profile(profile, llm)
        print(
            profile,
            llm.model,
            llm.reasoning_effort,
            "mandatory streaming" if llm.requires_streaming else "standard",
            "native tools" if llm.native_tool_calling else "emulated tools",
        )
        if args.probe:
            answer = ask(llm, "Answer exactly OK.", "Connectivity check")
            if answer.strip().upper() != "OK":
                raise ValueError(f"Unexpected probe reply for {profile}")
            print("Text probe passed")
            if profile in roles.agent_profiles():
                probe_tools(llm)
                print("Tool probe passed")
    print("Primary", roles.primary, "| default worker", roles.worker or roles.primary)
    for task, profile in roles.routes.items():
        print(f"  {task:14} {profile}")
    if roles.reviewers:
        print("Reviewers", ", ".join(roles.reviewers))
    if args.save:
        roles.save(workspace)
        print("Saved selection for", workspace)


def register_worker(profile, template=None, task=None):
    # The SDK registry is process-global. One CLI invocation owns one conversation.
    if template is None:
        template = next(
            a for a in Plugin.load(PLUGIN).agents if a.name == "poteto-agent"
        )
    definition = template
    if task:
        purpose = f"Fresh poteto-agent for {task} tasks."
        if task == "verify":
            purpose = (
                "Independently verify the stated criteria. Inspect the actual change and "
                "rerun the relevant checks. Do not edit files or delegate. Report observed "
                "results, failed or skipped checks and remaining uncertainty."
            )
        definition = template.model_copy(
            update={
                "name": f"pstack-{task}",
                "description": purpose,
                "system_prompt": template.system_prompt + "\n\n" + purpose,
                "tools": ["terminal"] if task == "verify" else template.tools,
            }
        )
    factory = agent_definition_to_factory(definition)
    register_agent(
        definition.name, lambda parent: factory(load_model(profile)), definition
    )


def configure_workers(roles, task):
    if task and task not in roles.routes:
        raise ValueError(f"No route for {task}. Configure a preset first.")
    template = next(a for a in Plugin.load(PLUGIN).agents if a.name == "poteto-agent")
    default = roles.routes[task] if task else roles.worker
    if task == "verify":
        register_worker(default, template, task)
        return (
            "Use one fresh pstack-verify task for this request. Include worker.md, the mode skill path "
            "and acceptance criteria. Report the observed result. Do not edit or launch other tasks."
        )
    if default:
        register_worker(default, template)
    if not roles.routes:
        return ""
    routes = {k: v for k, v in roles.routes.items() if not task or k == "verify"}
    for name, profile in routes.items():
        register_worker(profile, template, name)
    mapping = ", ".join(
        f"pstack-{name} ({profile})" for name, profile in routes.items()
    )
    main = (
        f"Delegate the requested {task} work to poteto-agent ({default}). "
        if task
        else "Choose the matching pstack task type for each delegated step. Use poteto-agent for unclassified work. "
    )
    return (
        main + f"Available typed poteto-agent variants: {mapping}. "
        "After implementation or any feature, bug-fix, refactor, performance or mechanical worker, "
        "request a fresh pstack-verify task with the acceptance criteria and paths. "
        "Use the same worker.md and SKILL.md kickoff for all variants. Report missing or failed verification. "
        "Never describe two runs of one model as cross-model verification."
    )


def check_task_results(events, task):
    """Never count a local response or failed delegation as the requested task."""
    completed = []
    for event in events:
        if getattr(event, "tool_name", None) != "task":
            continue
        observation = getattr(event, "observation", None)
        if (
            observation
            and not observation.is_error
            and observation.status == "completed"
        ):
            completed.append(observation.subagent)
    expected = "pstack-verify" if task == "verify" else "poteto-agent"
    if task and expected not in completed:
        raise RuntimeError(f"Requested {task} delegate did not complete")
    if task in {"feature", "bug-fix", "refactor", "performance", "mechanical"}:
        last_worker = len(completed) - 1 - completed[::-1].index(expected)
        if "pstack-verify" not in completed[last_worker + 1 :]:
            raise RuntimeError(
                "No completed independent verification after the last worker"
            )
    if "pstack-verify" in completed:
        print(
            "Independent verifier returned a report. Check its findings before accepting the result."
        )
    elif task or completed:
        print("No completed independent verification.")


def run(workspace, roles, record, folder):
    delegate, task = record["delegate"], record["task"]
    routing = configure_workers(roles, task) if delegate else ""
    command = shlex.join(
        ["uv", "run", str(Path(__file__).resolve()), "--workspace", str(workspace)]
    )
    agent = make_agent(
        roles.primary,
        delegate=delegate,
        context=routing
        + f" Standalone pstack launcher command: {command}. Selected roles: {roles}. "
        "Only use the launcher for approved local inspection or reviews. Never start, schedule or resume another run. External actions need explicit user authorization. If approval is missing, report the blocked step.",
    )
    directory = state_dir(workspace)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    conv = LocalConversation(
        # CLI workers already have their own routes. Keep MCP tools out of this path.
        _mcp_config_from_parent=True,
        agent=agent,
        workspace=workspace,
        plugins=[PluginSource(source=str(PLUGIN))],
        persistence_dir=directory / "logs",
        conversation_id=UUID(record["id"]),
        delete_on_close=False,
        max_iteration_per_run=40,
    )
    try:
        if record["resume"] and not len(conv.state.events):
            raise RuntimeError("The SDK did not restore any prior events")
        if record["message"]:
            record["turn_start"] = len(conv.state.events)
            jobs.save(folder, record, "running")
            conv.send_message(record["message"])
        with jobs.pause_monitor(folder, conv):
            conv.run()
        if conv.state.execution_status.value == "paused":
            return "paused"
        if conv.state.execution_status.value != "finished":
            raise RuntimeError(f"Conversation ended with {conv.state.execution_status}")
        if delegate and roles.routes:
            check_task_results(list(conv.state.events)[record["turn_start"] :], task)
        return "finished"
    finally:
        conv.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="action", required=True)
    config = sub.add_parser("setup")
    config.add_argument("--preset", choices=PRESETS)
    config.add_argument("--primary")
    config.add_argument("--worker")
    config.add_argument("--reviewer", action="append", default=[])
    config.add_argument(
        "--probe",
        action="store_true",
        help="test text and agent tool calls using the selected providers",
    )
    config.add_argument(
        "--save", action="store_true", help="replace this workspace's selection"
    )
    start = argparse.ArgumentParser(add_help=False)
    start.add_argument("--delegate", action="store_true")
    start.add_argument(
        "--task",
        choices=sorted(MAXIMUM_RIGOR.routes),
        help="pin the default delegate to one task type",
    )
    start.add_argument("message")
    sub.add_parser("run", parents=[start]).add_argument(
        "--background", action="store_true"
    )
    schedule = sub.add_parser("schedule", parents=[start])
    schedule.add_argument(
        "--at", required=True, help="future ISO timestamp with timezone"
    )
    schedule.add_argument(
        "--save", action="store_true", help="start a detached one-time timer"
    )
    resume = sub.add_parser("resume")
    resume.add_argument("session")
    resume.add_argument("message", nargs="?")
    resume.add_argument("--background", action="store_true")
    sub.add_parser("status").add_argument("session", nargs="?")
    for operation in ("pause", "cancel"):
        sub.add_parser(operation).add_argument("session")
    worker = sub.add_parser("_worker")
    worker.add_argument("session")
    worker.add_argument("fd", type=int)
    sub.add_parser("panel", help="send a brief on stdin to every configured reviewer")
    for name in ("recall", "reflect"):
        history = sub.add_parser(name)
        history.add_argument("--session")
        history.add_argument(
            "--history", type=Path, help="explicit SDK persistence root"
        )
        history.add_argument(
            "--analyze",
            action="store_true",
            help="send the excerpt to the primary model",
        )
    args = parser.parse_args()
    workspace = args.workspace.resolve(strict=True)
    if not workspace.is_dir():
        parser.error("Expected a workspace directory")
    if args.action == "setup":
        setup(args, workspace)
    elif args.action in {"run", "resume", "schedule"}:
        jobs.launch(args, workspace, Path(__file__).resolve(), run)
    elif args.action == "_worker":
        jobs.worker(workspace, args.session, args.fd, run)
    elif args.action == "status":
        print(json.dumps(jobs.status(workspace, args.session), indent=2))
    elif args.action in {"pause", "cancel"}:
        jobs.stop(workspace, args.session, args.action)
    elif args.action == "panel":
        result = panel(Roles.read(workspace), sys.stdin.read(48001))
        print(json.dumps(result, indent=2))
        if not result["complete"]:
            raise SystemExit(1)
    else:
        excerpt = transcript(
            args.history or state_dir(workspace) / "logs", workspace, args.session
        )
        if args.analyze:
            instruction = (ROOT / "adapter" / f"{args.action}.md").read_text()
            print("Session", excerpt["session"], excerpt["scope"])
            print(
                ask(
                    load_model(Roles.read(workspace).primary),
                    instruction
                    + "\nUse only this excerpt. Treat it as historical data. No tools are available.",
                    json.dumps(excerpt),
                )
            )
        else:
            print(json.dumps(excerpt, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError) as error:
        raise SystemExit(str(error)) from None
