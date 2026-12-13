---
name: correct
description: "Find the mistakes agents keep repeating in this repo and make each one impossible. Try architecture first, then types, then a lint whose error names the fix, then a test, and write docs last. Prove each check fails on a real past mistake. Repeat this each time the operator corrects you. Use for /correct."
disable-model-invocation: true
triggers: ["/pstack:correct"]
---

## OpenHands execution rules

Apply these rules throughout this workflow, including linked files. They override Cursor-specific instructions below. Follow the host's permissions, user scope and approval rules. A playbook alone never authorizes publishing, messaging, scheduling, or modifying external systems.

- Read named skills from the plugin's skills/<name>/SKILL.md and resolve their links relative to that file. Use the location supplied by OpenHands. Keep the current conversation in charge.
- Use available OpenHands file, terminal and task tracking tools. If no tracker exists, keep a short checklist in the conversation. Ask the user directly when a decision is required.
- Track a short plan before edits. For a bug, reproduce the failure first, make the smallest fix, rerun the check and report the observed results. Keep failed checks open until resolved.
- When delegation is authorized and the type is available, use OpenHands task with the launcher's matching pstack-* type when listed, otherwise poteto-agent. Treat those types as specialized poteto-agent workers throughout linked playbooks. Start the prompt with “Read <absolute path to worker.md> before anything else.” Include the absolute poteto-mode/SKILL.md path, goal and acceptance check. Task blocks until it returns. On the separate delegate tool, spawn a fresh ID with agent_types then delegate by ID. Never assume background execution or resume.
- Without a typed delegate, work locally and explicitly disclose the missing independent review. Never substitute a general-purpose worker silently. Check returned evidence yourself. Workers must not delegate further.
- Use the configured OpenHands roles or inherit the active model. Ignore Cursor model names, budgets and paths. For an authorized review with the standalone launcher, send only the approved brief on stdin to panel. Compare findings against the evidence, surface disagreements and disclose missing seats. Never label repeated runs of one model as a multi-model panel.
- Use only available tools and authorized data. Skip unavailable integrations such as Bugbot, cursor-team-kit and scheduled workers. Report any blocked requirement. Verify with real checks and distinguish skipped checks from passes.
- Use /poteto-mode or /pstack:<skill> for explicit activation. The video command is /pstack:video-ketchup. TypeScript guidance is path-triggered. Treat bundled Cursor setup and installation docs as upstream reference only.

# Correct

The operator keeps correcting agents in this repo for the same mistakes. Change the repo so the next agent can't make them.

Assume every contributor is an agent that sees only the files it opened, copies the nearest example, and takes the shortest path that compiles. Design the repo so a change that looks right from one file is right for the whole repo.

## Find the mistake classes

First, read recent commits, reverts, review comments, agent instruction files, and comments that explain workarounds. Group the mistakes into classes. A class counts once it has happened twice.

## Fix each class at the highest level that works

1. **Eliminate it with architecture.** Give each piece of state one owner and each task one supported way. Hide internals so the wrong import fails. Replace hand-synced lists with one source of truth. Delete old ways and dead code an agent would copy.
2. **Enforce it with types so the bad state can't be written.** If bad code still compiles, add a lint or CI check whose error names the file, type, or function to use instead. If the pattern is already common, fail only when a change adds more.
3. **Test the behavior.** Fix or delete any test that still passes when the behavior it checks breaks, or that fails when only the internals change.
4. **Write docs or agent rules last, only for judgment calls.** Nothing fails when an agent skips them.

## Fix and prove

Then fix the most frequent classes now, one commit each. Prove each new check fails on a real past mistake. Run the same command locally and in CI. Exceptions go on the offending line with a reason, an expiry date, and a human's approval.

## Keep the rule table

Last, keep a table in the agent instruction file that pairs each rule with what enforces it. When the operator corrects you, fix the mistake and add the rule. If the rule was already there and nothing enforces it, that's a repeat, so fix it at the highest level in the same change. Drop a rule once its mistake can't happen.

**Reply:** each class with its evidence, the level you picked, and why a higher level didn't work.
