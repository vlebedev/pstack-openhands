---
name: setup-pstack
description: Explain OpenHands model setup.
triggers: ["/pstack:setup-pstack"]
disable-model-invocation: true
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

# Setup pstack on OpenHands

In Agent Canvas with pstack_setup available, use that tool with the absolute workspace path. Present the preset and selection status. Explain that the user selects Astra Medium in the OpenHands model picker. Explain local shell access, cross-provider sharing and charges. Only set save=true with permission to replace this workspace's selection. Confirm selected is true. Never request API keys in chat. Use /poteto-mode for approved work.

By default a worker inherits the conversation model. The optional standalone launcher maps primary, worker and reviewer roles to existing OpenHands SDK profiles. It never needs raw credentials. Ignore upstream model slugs and reasoning budgets.

If the launcher path is supplied, run its setup command without arguments to see profile names and the current workspace's selection. Preview Maximum Rigor with setup --preset maximum-rigor. Show the task routes, dedicated verifier and review panel. For manual selection, ask which roles should change. Preview the full replacement with setup --primary NAME --worker NAME --reviewer NAME --reviewer OTHER. Choose zero, two or three reviewer seats. Reusing a profile gives same-model reviews. Explain which data each role receives. Only add --probe for an authorized model check and --save after the user approves the displayed selection. Never change SDK profiles, plugin files or repo settings. A saved selection takes effect on the next launch.

Without the launcher or pstack_setup, explain the active host capabilities and limitations. Start with /poteto-mode or /pstack:tdd. Never claim configuration was saved without checking it.
