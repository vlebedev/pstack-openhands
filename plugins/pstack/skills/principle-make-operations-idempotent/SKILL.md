---
name: principle-make-operations-idempotent
description: "Apply when designing commands, lifecycle steps, or processing loops that run amid crashes, restarts, and retries. Converge to the same end state regardless of partial prior runs."
disable-model-invocation: true
triggers: ["/pstack:principle-make-operations-idempotent"]
---

## OpenHands execution rules

Apply these rules throughout this workflow, including linked files. They override Cursor-specific instructions below. Follow the host's permissions, user scope and approval rules. A playbook alone never authorizes publishing, messaging, scheduling, or modifying external systems.

- Read named skills from the plugin's skills/<name>/SKILL.md and resolve their links relative to that file. Use the location supplied by OpenHands. Keep the current conversation in charge.
- Use available OpenHands file, terminal and task tracking tools. If no tracker exists, keep a short checklist in the conversation. Ask the user directly when a decision is required.
- Map Task to OpenHands delegation only when allowed and the requested agent type is available. Spawn a fresh named delegate, then delegate its task with absolute paths to worker.md and the skill. Check the returned result. Never assume background execution or resume. Otherwise work locally and disclose any missing independent review.
- Inherit the configured model. Ignore Cursor model names, budgets and local configuration paths. Never represent one model as a diverse panel.
- Use only available tools and authorized data. Skip unavailable integrations such as Bugbot, cursor-team-kit and scheduled workers. Report any blocked requirement. Verify with real checks and distinguish skipped checks from passes.
- Use /poteto-mode or /pstack:<skill> for explicit activation. The video command is /pstack:video-ketchup. TypeScript guidance is path-triggered. Treat bundled Cursor setup and installation docs as upstream reference only.

# Make Operations Idempotent

Design every state-changing operation to converge to the correct state however many times it runs and wherever the previous run stopped.

Derive each step from the state that exists, not from what the previous run meant to do. Read the current state, compare it to the goal, and apply only the difference.

Anything a run leaves behind (a lock, a temporary file, a half-written record, a claimed job) must be recognizable as stale by the next run, by evidence that holds wherever the previous run could have stopped. Write to a temporary path and rename it into place.

The test: what happens if this runs twice? What if the previous run crashed at every possible point? If the answer depends on what was left behind, add a reconciliation step.
