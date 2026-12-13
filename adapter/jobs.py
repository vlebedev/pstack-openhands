"""Workspace-local session state and POSIX process lifecycle for the launcher."""

import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from contextlib import contextmanager
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from .roles import Roles, state_dir

ACTIVE = {"scheduled", "starting", "running"}


def timestamp():
    return datetime.now(UTC).isoformat()


def due_time(value):
    when = datetime.fromisoformat(value)
    if when.utcoffset() is None or when <= datetime.now(UTC):
        raise ValueError("Use a future ISO 8601 timestamp with UTC offset or Z")
    return when.astimezone(UTC).isoformat()


@contextmanager
def lock(path, *, wait=False):
    import fcntl

    with path.open("a") as handle:
        try:
            fcntl.flock(
                handle, fcntl.LOCK_EX if wait else fcntl.LOCK_EX | fcntl.LOCK_NB
            )
        except BlockingIOError:
            raise RuntimeError(f"Already running: {path.parent}") from None
        # Closing the last copy releases the lock, including a detached child's copy.
        yield handle.fileno()


def save(folder, record, status):
    record.update(status=status, updated=timestamp())
    with tempfile.NamedTemporaryFile(mode="w", dir=folder, delete=False) as f:
        json.dump(record, f)
    Path(f.name).replace(folder / "job.json")


def read(folder, workspace):
    path = folder / "job.json"
    if not path.is_file():
        raise ValueError(f"No launcher job for {folder.name}")
    record = json.loads(path.read_text())
    if record["workspace"] != str(workspace) or record["id"] != folder.name:
        raise ValueError("Job does not belong to this workspace")
    return record


def job_dir(workspace, session):
    return state_dir(workspace) / "jobs" / UUID(session).hex


def status(workspace, session=None):
    root = state_dir(workspace) / "jobs"
    folders = (
        [job_dir(workspace, session)]
        if session
        else [p.parent for p in root.glob("*/job.json")]
    )
    rows = []
    for folder in folders:
        record = read(folder, workspace)
        row = {
            key: record[key]
            for key in ("id", "status", "updated", "at", "task", "delegate")
        }
        if row["status"] in ACTIVE:
            try:
                with lock(folder / "owner"):
                    latest = read(folder, workspace)["status"]
                    row["status"] = "interrupted" if latest in ACTIVE else latest
            except RuntimeError:
                if (folder / "stop").exists():
                    row["status"] = "stop-requested"
        if session:
            row["output"] = (
                str(folder / "output.log") if (folder / "output.log").exists() else None
            )
            row["error"] = record.get("error")
        rows.append(row)
    return sorted(rows, key=lambda row: row["updated"], reverse=True)


def stop(workspace, session, action):
    folder = job_dir(workspace, session)
    if not folder.is_dir():
        raise ValueError("Unknown launcher session")
    with lock(folder / "transition", wait=True):
        current = status(workspace, session)[0]["status"]
        if action == "cancel" and current not in {"scheduled", "starting"}:
            raise ValueError(
                "Only pending jobs can be cancelled. Use pause for running work."
            )
        if action == "pause" and current != "running":
            raise ValueError("Only running jobs can be paused")
        (folder / "stop").touch()
    print("Stop requested for", folder.name)


def check_resume(workspace, record, message):
    file = state_dir(workspace) / "logs" / record["id"] / "base_state.json"
    if not file.is_file():
        raise ValueError("No SDK checkpoint. Start a new run.")
    state = json.loads(file.read_text())
    if UUID(state["id"]).hex != record["id"] or state["workspace"][
        "working_dir"
    ] != str(workspace):
        raise ValueError("SDK session or workspace mismatch")
    if not message and state["execution_status"] != "paused":
        raise ValueError("Provide a follow-up message unless the SDK session is paused")
    if message and state["execution_status"] not in {
        "finished",
        "paused",
        "error",
        "stuck",
    }:
        raise ValueError("Checkpoint is not ready for a follow-up")


@contextmanager
def pause_monitor(folder, conversation):
    done = threading.Event()

    def monitor():
        while not done.wait(0.25):
            if (folder / "stop").exists():
                conversation.pause()
                return

    thread = threading.Thread(target=monitor, daemon=True)
    thread.start()
    try:
        yield
    finally:
        done.set()
        thread.join()


def execute(workspace, folder, runner):
    record = read(folder, workspace)
    try:
        stop_file = folder / "stop"
        while record["at"] and not stop_file.exists():
            delay = datetime.fromisoformat(record["at"]).timestamp() - time.time()
            if delay <= 0:
                break
            time.sleep(min(1, delay))
        with lock(folder / "transition", wait=True):
            if stop_file.exists():
                save(folder, record, "cancelled")
                return
            save(folder, record, "running")
        with lock(state_dir(workspace) / "workspace.lock"):
            if not workspace.is_dir() or workspace.resolve() != workspace:
                raise ValueError("Workspace no longer available at its original path")
            roles = Roles(**record["roles"])
            if roles != Roles.read(workspace):
                raise ValueError("Workspace role selection changed since launch")
            if record["resume"]:
                check_resume(workspace, record, record["message"])
            result = runner(workspace, roles, record, folder)
            save(folder, record, result)
    except BaseException as exc:
        record["error"] = type(exc).__name__
        save(folder, record, "failed")
        raise


def launch(args, workspace, launcher, runner):
    at = due_time(args.at) if args.action == "schedule" else None
    resume = args.action == "resume"
    if not resume and args.task and not args.delegate:
        raise ValueError("--task requires --delegate")
    if args.message is not None and not args.message.strip():
        raise ValueError("Please supply a nonempty message")
    roles = Roles.read(workspace)
    if not resume and args.task and args.task not in roles.routes:
        raise ValueError("No matching route. Configure a preset first.")
    background = bool(at) or args.background
    if at and not args.save:
        print(
            "Preview only. One run at",
            at,
            "in",
            workspace,
            "with",
            roles.primary,
            "delegation",
            args.delegate,
            "task",
            args.task,
            ". Add --save to launch.",
        )
        return
    directory = state_dir(workspace) / "jobs"
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    folder = job_dir(workspace, args.session if resume else str(uuid4()))
    if not resume:
        folder.mkdir(mode=0o700)
    elif not folder.is_dir():
        raise ValueError("Unknown launcher session")
    with lock(folder / "owner") as fd:
        if resume:
            record = read(folder, workspace)
            check_resume(workspace, record, args.message)
            if Roles(**record["roles"]) != roles:
                raise ValueError("Restore the session's original role selection first")
        else:
            record = {
                "id": folder.name,
                "workspace": str(workspace),
                "delegate": args.delegate,
                "task": args.task,
                "roles": asdict(roles),
                "turn_start": 0,
            }
        record.update(message=args.message, resume=resume, at=at, error=None)
        (folder / "stop").unlink(missing_ok=True)
        save(folder, record, "scheduled" if at else "starting")
        print("Session", folder.name, flush=True)
        if background:
            try:
                with (folder / "output.log").open("ab") as out:
                    subprocess.Popen(
                        [
                            sys.executable,
                            "-u",
                            str(launcher),
                            "--workspace",
                            str(workspace),
                            "_worker",
                            folder.name,
                            str(fd),
                        ],
                        pass_fds=(fd,),
                        start_new_session=True,
                        stdin=subprocess.DEVNULL,
                        stdout=out,
                        stderr=subprocess.STDOUT,
                    )
            except OSError:
                save(folder, record, "failed")
                raise
            print("Output", folder / "output.log")
        else:
            execute(workspace, folder, runner)


def worker(workspace, session, fd, runner):
    import fcntl

    folder = job_dir(workspace, session)
    if not os.path.samestat(os.fstat(fd), (folder / "owner").stat()):
        raise ValueError("Expected an inherited session lock")
    os.set_inheritable(fd, False)
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if read(folder, workspace)["status"] not in {"starting", "scheduled"}:
        raise ValueError("Job already started")
    execute(workspace, folder, runner)
