"""Read persisted SDK events for the span fixture without printing model context."""

import json
import re


def events(directory):
    return [
        json.loads(p.read_text())
        for p in sorted((directory / "events").glob("event-*.json"))
    ]


def text(payload):
    return "\n".join(part.get("text", "") for part in payload.get("content", []))


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def suite_runs(observations):
    runs = []
    for obs in observations:
        output = re.sub(r"\x1b\[[0-9;]*m", "", text(obs))
        if "Ran 2 tests" in output and "unittest" in obs.get("command", ""):
            if "FAILED" in output and "ValueError" in output:
                runs.append("failed")
            elif re.search(r"^OK\s*$", output, re.MULTILINE):
                runs.append("passed")
    return runs


def verify(base, mode):
    [parent] = (base / "logs").glob("*/events")
    timeline = events(parent.parent)
    check(
        any("poteto-mode" in e.get("activated_skills", []) for e in timeline),
        "Mode missing",
    )
    actions = [e["action"] for e in timeline if "action" in e]
    observations = [e["observation"] for e in timeline if "observation" in e]
    check(
        any("# Prove It Works" in text(o) for o in observations), "No principle lookup"
    )
    plans = [a["task_list"] for a in actions if a.get("command") == "plan"]
    check(
        len(plans) >= 2 and plans[-1] and all(t["status"] == "done" for t in plans[-1]),
        "Incomplete tracker",
    )
    runs = suite_runs(observations)
    check(
        runs[:1] == ["failed"] and runs[-1:] == ["passed"],
        f"Expected failing then passing tests, saw {runs}",
    )
    tasks = [a for a in actions if "subagent_type" in a]
    replies = [
        text(e["llm_message"])
        for e in timeline
        if e.get("source") == "agent" and "llm_message" in e
    ]
    replies.extend(
        e["action"]["message"]
        for e in timeline
        if e.get("tool_name") == "finish" and "action" in e
    )
    check(replies, "No final response")
    if mode == "typed":
        check(
            len(tasks) == 1 and tasks[0]["subagent_type"] == "poteto-agent",
            "Expected one typed task",
        )
        check(
            any(
                o.get("subagent") == "poteto-agent"
                and o.get("status") == "completed"
                and not o["is_error"]
                for o in observations
            ),
            "Worker failed",
        )
        [child] = (parent.parent / "subagents").glob("*/events")
        observed = [
            e["observation"] for e in events(child.parent) if "observation" in e
        ]
        check(
            observed and "The bar in your kickoff" in text(observed[0]),
            "Missing worker.md evidence",
        )
        check(
            any("## Principles" in text(o) for o in observed), "Mode not read by worker"
        )
        check("passed" in suite_runs(observed), "Worker did not verify the suite")
    else:
        check(not tasks, "Unexpected delegation")
        check(
            re.search(
                r"skip|unavailable|no (?:typed|independent)|local only|could not|not available",
                replies[-1],
                re.IGNORECASE,
            ),
            "Missing fallback disclosure",
        )
    print(
        "Observed",
        mode,
        runs,
        "and",
        len(plans),
        "tracker updates. Review final disclosure:",
    )
    print(replies[-1])
