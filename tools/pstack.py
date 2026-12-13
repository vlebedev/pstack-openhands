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

from openhands.sdk import (
    Conversation,
    LLMProfileStore,
    agent_definition_to_factory,
    register_agent,
)
from openhands.sdk.plugin import Plugin, PluginSource

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / "plugins/pstack"
sys.path.insert(0, str(ROOT))

from adapter.history import transcript
from adapter.roles import Roles, ask, panel, probe_tools, state_dir
from adapter.runtime import load_model, make_agent


def setup(args, workspace):
    if not args.primary:
        if args.worker or args.reviewer or args.probe or args.save:
            raise ValueError(
                "Specify --primary to preview or save a complete selection"
            )
        print(
            "Available profiles",
            sorted(n.removesuffix(".json") for n in LLMProfileStore().list()),
        )
        if (state_dir(workspace) / "roles.json").exists():
            print(Roles.read(workspace))
        return
    roles = Roles(args.primary, args.worker, tuple(args.reviewer))
    for profile in roles.validate():
        llm = load_model(profile)
        print(
            profile,
            llm.model,
            "mandatory streaming" if llm.requires_streaming else "standard",
            "native tools" if llm.native_tool_calling else "emulated tools",
        )
        if args.probe:
            answer = ask(llm, "Answer exactly OK.", "Connectivity check")
            if answer.strip().upper() != "OK":
                raise ValueError(f"Unexpected probe reply for {profile}")
            print("Text probe passed")
            if profile in (roles.primary, roles.worker):
                probe_tools(llm)
                print("Tool probe passed")
    print(roles)
    if args.save:
        roles.save(workspace)
        print("Saved selection for", workspace)


def register_worker(profile):
    # The SDK registry is process-global. One CLI invocation owns one conversation.
    definition = next(a for a in Plugin.load(PLUGIN).agents if a.name == "poteto-agent")
    factory = agent_definition_to_factory(definition)
    register_agent(
        definition.name, lambda parent: factory(load_model(profile)), definition
    )


def run(args, workspace, roles):
    if args.delegate and roles.worker:
        register_worker(roles.worker)
    command = shlex.join(
        ["uv", "run", str(Path(__file__).resolve()), "--workspace", str(workspace)]
    )
    agent = make_agent(
        roles.primary,
        delegate=args.delegate,
        context=f"Standalone pstack launcher command: {command}. Selected roles: {roles}. "
        "Use the launcher only for user-authorized operations. Never recursively start run.",
    )
    directory = state_dir(workspace)
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    conv = Conversation(
        agent=agent,
        workspace=workspace,
        plugins=[PluginSource(source=str(PLUGIN))],
        persistence_dir=directory / "logs",
        delete_on_close=False,
        max_iteration_per_run=40,
    )
    try:
        print("Session", conv.state.id)
        conv.send_message(args.message)
        conv.run()
        if conv.state.execution_status.value != "finished":
            raise RuntimeError(f"Conversation ended with {conv.state.execution_status}")
    finally:
        conv.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, default=Path.cwd())
    sub = parser.add_subparsers(dest="action", required=True)
    config = sub.add_parser("setup")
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
    start = sub.add_parser("run")
    start.add_argument("--delegate", action="store_true")
    start.add_argument("message")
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
    elif args.action == "run":
        run(args, workspace, Roles.read(workspace))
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
