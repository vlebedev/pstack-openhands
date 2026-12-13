"""Read a bounded projection of one local OpenHands conversation."""

import json
from pathlib import Path
from uuid import UUID


def transcript(root, workspace, session=None):
    workspace = workspace.resolve()
    selected_id = UUID(session) if session else None
    candidates = []
    for folder in root.iterdir() if root.is_dir() else ():
        if folder.is_symlink() or not folder.is_dir():
            continue
        try:
            cid = UUID(folder.name)
        except ValueError:
            continue
        if selected_id and cid != selected_id:
            continue
        state = folder / "base_state.json"
        events = folder / "events"
        if state.is_symlink() or not state.is_file() or events.is_symlink():
            continue
        meta = json.loads(state.read_text())
        if not selected_id and meta.get("execution_status") != "finished":
            continue
        path = meta.get("workspace", {}).get("working_dir")
        if (
            not path
            or not Path(path).is_absolute()
            or Path(path).resolve() != workspace
        ):
            continue
        if meta.get("id") and UUID(meta["id"]) != cid:
            continue
        files = sorted(
            p for p in events.glob("event-*.json") if not p.is_symlink() and p.is_file()
        )
        if files:
            candidates.append((files[-1].stat().st_mtime_ns, folder.name, files))
    if not candidates:
        raise ValueError("No saved conversation for this workspace and selection")
    _, selected, files = max(candidates)
    lines = []
    for path in files[-100:]:
        event = json.loads(path.read_text())
        source = event.get("source")
        if event.get("kind") == "MessageEvent" and source in {"agent", "user"}:
            skills = event.get("activated_skills") or []
            if skills:
                lines.append("activated skills: " + ", ".join(skills)[:500])
            content = event["llm_message"]["content"]
            body = " ".join(c["text"] for c in content if c.get("type") == "text")
            if body:
                lines.append(f"{source}: {body[:1800]}")
        elif event.get("kind") == "ActionEvent" and event.get("tool_name") == "finish":
            lines.append("agent: " + event["action"]["message"][:1800])
        elif (
            event.get("kind") == "ObservationEvent"
            and event.get("tool_name") == "terminal"
        ):
            lines.append(
                f"terminal exit {event['observation'].get('exit_code', 'unknown')}"
            )
        elif (
            event.get("kind") == "ObservationEvent" and event.get("tool_name") == "task"
        ):
            obs = event["observation"]
            lines.append(
                f"delegate {obs.get('subagent', 'unknown')}: {obs.get('status', 'unknown')}"[
                    :500
                ]
            )
    if not lines:
        raise ValueError("No visible history in the latest 100 events")
    return {
        "session": selected,
        "scope": "Last 100 events, 1800 characters per message, skill names and tool status, 24000 characters total",
        "history": "\n".join(lines)[-24000:],
    }
