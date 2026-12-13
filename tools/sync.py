"""Preview upstream pstack changes. Pass --apply to update the pin and distribution."""

import argparse
import json
import re
import subprocess
import tempfile
from pathlib import Path

import generate

ROOT = generate.ROOT
API = "repos/cursor/plugins"
# Heuristics for review, never a claim of tool compatibility.
PRIMITIVES = re.compile(
    r"\b(?:[A-Z][a-z]+){2,}[A-Za-z0-9]*\b|\b(?:Task|Agent|Skill|Bugbot|Cursor)\b"
    r"|\.cursor/[\w.-]+|\bmcp__[\w-]+|`/[a-z][\w-]*|\b(?:[a-z]+_)+[a-z]+(?=[:=])"
)


def api(path):
    return json.loads(subprocess.check_output(["gh", "api", f"{API}/{path}"]))


def tree(sha):
    if not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError("Invalid GitHub revision")
    data = api(f"git/trees/{sha}")
    if data["truncated"]:
        raise ValueError("Truncated Git tree")
    for entry in data["tree"]:
        if entry["path"] == "pstack" and entry["type"] == "tree":
            return entry["sha"]
    raise ValueError("Upstream pstack directory missing")


def review(old, new):
    for path in generate.differences(new, old):
        before, after = old / path, new / path
        if not after.exists():
            yield f"Removed {path}"
        elif after.suffix == ".md":
            known = (
                set(PRIMITIVES.findall(before.read_text()))
                if before.exists()
                else set()
            )
            added = sorted(set(PRIMITIVES.findall(after.read_text())) - known)
            if added:
                yield f"Review platform references in {path} — {', '.join(added)}"
        if after.exists() and (
            after.stat().st_mode & 0o100
            or "scripts" in path.parts
            or after.suffix not in {".md", ".png", ".jpg", ".svg"}
        ):
            yield f"Review script, metadata or other asset {path}"


def sync(apply):
    pin = json.loads((ROOT / "upstream.json").read_text())
    head = api("commits/main")["sha"]
    if tree(pin["commit"]) == tree(head):
        print("No upstream pstack changes.")
        return
    print(f"https://github.com/cursor/plugins/compare/{pin['commit']}...{head}")
    if apply:
        status = subprocess.check_output(
            ["git", "status", "--porcelain", "--", "upstream.json", "plugins/pstack"],
            cwd=ROOT,
        )
        if status:
            raise SystemExit("Save local pin and distribution edits before applying.")
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        work = Path(tmp)
        old = generate.fetch(work, pin)
        candidate = {**pin, "commit": head}
        new = generate.fetch(work, candidate)
        candidate["version"] = json.loads((new / "plugin.json").read_text())["version"]
        print(f"Upstream {pin['version']} → {candidate['version']} at {head}")
        for notice in review(old, new):
            print(notice)
        generated = work / "generated"
        generate.build(new, generated, candidate)
        changes = generate.differences(generated, generate.OUTPUT)
        print(f"{len(changes)} generated files changed")
        for path in changes:
            print(f"  {path}")
        if apply:
            generate.install(generated, candidate)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--apply", action="store_true", help="write reviewed candidate files"
    )
    sync(parser.parse_args().apply)
