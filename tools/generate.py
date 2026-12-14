"""Build the portable OpenHands plugin from the pinned GitHub snapshot."""

import argparse
import json
import re
import shutil
import subprocess
import tarfile
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "plugins/pstack"
ADAPTER = ROOT / "adapter"


def fetch(tmp, pin):
    if (pin["repository"], pin["path"]) != ("cursor/plugins", "pstack"):
        raise ValueError("Expected cursor/plugins/pstack")
    sha = pin["commit"]
    if not re.fullmatch("[a-f0-9]{40}", sha):
        raise ValueError("Expected a full commit SHA")
    archive = tmp / "source.tar.gz"
    with archive.open("wb") as out:
        subprocess.run(
            ["gh", "api", f"repos/{pin['repository']}/tarball/{sha}"],
            stdout=out,
            check=True,
        )
    with tarfile.open(archive) as tar:
        root = tar.next().name.split("/")[0]
        if not root.endswith("-" + sha[:7]):
            raise ValueError("Unexpected GitHub archive revision")
        prefix = f"{root}/{pin['path']}/"
        for entry in tar:
            if entry.name.startswith(prefix) and not entry.isdir():
                if not entry.isfile():
                    raise ValueError(f"Expected regular file: {entry.name}")
                tar.extract(entry, tmp, filter="data")
    return tmp / root / pin["path"]


def replace_section(body, start, end, replacement):
    if (
        body.count(start) != 1
        or body.count(end) != 1
        or body.index(start) >= body.index(end)
    ):
        raise ValueError(f"Review upstream section beginning {start}")
    return body.split(start)[0] + replacement + body[body.index(end) :]


def adapt(path, rules, *, agent=False):
    start, header, body = path.read_text().split("---\n", 2)
    name = path.stem if agent else path.parent.name
    if start or f"name: {name}\n" not in header:
        raise ValueError(f"Unexpected front matter in {path}")
    if agent:
        header += "tools: [terminal, file_editor]\n"
        header = re.sub(r"^(model|is_background):.*\n", "", header, flags=re.MULTILINE)
        if name == "poteto-agent":
            intro, marker, rest = body.partition("With no path,")
            if not marker or "\n" in rest.strip() or "Navigate to a leaf" not in rest:
                raise ValueError("Review upstream agent fallback")
            body = (
                intro
                + "If the path is missing, request it from the parent. Read the leaf skill for each principle you apply.\n"
            )
    elif name == "typescript-best-practices":
        if 'paths: ["**/*.ts", "**/*.tsx"]' not in header:
            raise ValueError("Review TypeScript path activation")
    else:
        if re.search(r"^(triggers|inputs|paths):", header, re.MULTILINE):
            raise ValueError(f"Review upstream activation in {path}")
        # SDK keywords treat a hyphen as a boundary. Avoid matching both ketchup skills.
        command = "video-ketchup" if name == "ketchup-video" else name
        triggers = [f"/pstack:{command}"]
        if name == "poteto-mode":
            triggers.append("/poteto-mode")
            rules += (ADAPTER / "canvas.md").read_text()
            body = replace_section(
                body,
                '**Use `subagent_type: "poteto-agent"`',
                "The chat that receives `/poteto-mode`",
                "Use the launcher’s task-specific worker when listed, otherwise poteto-agent. ",
            )
            body = replace_section(
                body,
                "**Just do it.**",
                "**No is an acceptable answer.",
                "Work within the approved scope and host permissions.\n\n",
            )
            body = replace_section(
                body,
                "**Defaults for every `Task` call.**",
                "You own every subagent",
                "",
            )
        header += f"triggers: {json.dumps(triggers)}\n"
        if name == "setup-pstack":
            header += "disable-model-invocation: true\n"
            header = re.sub(
                r"^description:.*$",
                "description: Explain OpenHands model setup.",
                header,
                flags=re.MULTILINE,
            )
        if name in {"setup-pstack", "recall", "reflect"}:
            body = (ADAPTER / f"{name}.md").read_text()
    path.write_text(f"---\n{header}---\n\n{rules}\n{body.lstrip()}")


def build(src, dest, pin):
    manifest = json.loads((src / "plugin.json").read_text())
    if manifest["version"] != pin["version"]:
        raise ValueError("Review upstream version in upstream.json")
    dest.mkdir()
    for folder in ("skills", "docs", "assets"):
        shutil.copytree(src / folder, dest / folder)
    manifest["version"] = (ROOT / "VERSION").read_text().strip()
    manifest["repository"] = "https://github.com/vlebedev/pstack-openhands"
    manifest["homepage"] = manifest["repository"]
    (dest / "plugin.json").write_text(json.dumps(manifest, indent=2) + "\n")
    for file in ("LICENSE", "README.md"):
        shutil.copyfile(src / file, dest / file)
    agents = dest / "dev.openhands/agents"
    shutil.copytree(src / "agents", agents)
    rules = (ADAPTER / "openhands.md").read_text()
    shutil.copyfile(ADAPTER / "mcp.json", dest / "mcp.json")
    bridge = dest / "dev.openhands"
    shutil.copyfile(ADAPTER / "canvas.py", bridge / "canvas.py")
    (bridge / "adapter").mkdir()
    for module in ("runtime.py", "roles.py", "presets.py"):
        shutil.copyfile(ADAPTER / module, bridge / "adapter" / module)
    worker = dest / "skills/poteto-mode/worker.md"
    worker.write_text(
        rules
        + "\n"
        + replace_section(
            worker.read_text(),
            "- Never call a tool",
            "- PR title:",
            "- Return blocked decisions to the parent. Follow the operator’s PR instructions.\n",
        )
    )
    for path in (dest / "skills").glob("*/SKILL.md"):
        adapt(path, rules)
    for path in agents.glob("*.md"):
        adapt(path, rules, agent=True)


def inventory(folder):
    return {
        p.relative_to(folder): (p.read_bytes(), p.stat().st_mode & 0o100)
        for p in folder.rglob("*")
        if p.is_file()
    }


def differences(expected_dir, current_dir):
    expected, current = inventory(expected_dir), inventory(current_dir)
    return sorted(
        p for p in expected.keys() | current.keys() if expected.get(p) != current.get(p)
    )


def install(generated, pin=None):
    previous = generated.parent / "previous"
    pin_file = generated.parent / "candidate.json"
    if pin is not None:
        pin_file.write_text(json.dumps(pin, indent=2) + "\n")
    OUTPUT.parent.mkdir(exist_ok=True)
    if OUTPUT.exists():
        OUTPUT.rename(previous)
    try:
        generated.rename(OUTPUT)
        if pin is not None:
            pin_file.replace(ROOT / "upstream.json")
    except OSError:
        if not generated.exists():
            OUTPUT.rename(generated)
        if previous.exists():
            previous.rename(OUTPUT)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="compare without writing")
    args = parser.parse_args()
    pin = json.loads((ROOT / "upstream.json").read_text())
    with tempfile.TemporaryDirectory(dir=ROOT) as directory:
        tmp = Path(directory)
        generated = tmp / "generated"
        build(fetch(tmp, pin), generated, pin)
        changes = differences(generated, OUTPUT)
        if args.check and changes:
            raise SystemExit("Generated files differ:\n" + "\n".join(map(str, changes)))
        if changes:
            install(generated)
        print(
            f"pstack {pin['version']} | {len(inventory(OUTPUT))} files | {len(changes)} changed"
        )


if __name__ == "__main__":
    main()
