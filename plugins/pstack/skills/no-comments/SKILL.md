---
name: no-comments
description: "Spawn Comment Sicko, fix accepted findings, and offer encodings for claimed constraints."
disable-model-invocation: true
triggers: ["/pstack:no-comments"]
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

# No comments

Spawn Comment Sicko. Act on accepted findings.

Defer to Comment Sicko's fresh perspective.

## Scope

Use the caller's files or diff. Otherwise use the current diff against the base branch, default `main`, including the working tree.

## Steps

1. Spawn `Task` with `subagent_type: "comment-sicko"`. Pass the scope. Pick each subagent's reasoning level for the job, per the Subagents section of the **poteto-mode** skill. Do not restate its rules.
2. Inspect its report and diff. Reject application-code edits, scope escapes, exception-protected deletions, misstated `MUST KILL` reasons, and flags that treat kept intentional code as guilty. Reshape flags on our-code surprises stay actionable. Do not restore those comments. A keep survives only with proof it is about something we cannot change. Audit missed scoped lint and TypeScript suppressions. Correctness or safety suppressions stay actionable `MUST KILL`s. Restore deletions only with exact exceptions and scoped proof. Before accepting thin `IMPORTANT` or `do not remove` kills or keeps, trace their symbol or run `/why` on it. If a kill is ambiguous, do not restore. If a keep is refuted or still ambiguous, delete it. Revert and rerun one rejected report with the failure named. Reject a second, report it open, and fail `/no-comments`.
3. Fix trivial accepted flags directly by deleting a dead path, dropping a parameter, or using the real API. If any fix needs a shape, run `/architect` once for the accepted set and surrounding code. Stop at the sketch. Architect shapes. Step 4 implements.
4. Implement the smallest root-cause fix in scope. Remove every named workaround. If the root cause is out of scope, land the smallest in-scope fix and report the rest open. The **principle-fix-root-causes** and **principle-redesign-from-first-principles** skills guide intent only. Neither authorizes widening the fence nor fixing instances outside it. Never bolt on symptom guards.
5. Constraint comments say `do not remove`, `do not change wording`, or `talk to X before changing`. Leave keeps about things we cannot change. Offer the cheapest in-scope type, runtime, test, or CI lint. Wait for interactive approval. Unattended and eval require caller pre-approval. If approved, encode then delete. Otherwise delete, report the constraint open, and sketch out-of-scope work.
6. Report the deletion count, restored comments, reruns, architect sketch, fixes, encoding offers, encodings, unenforced constraints, and other open work.
