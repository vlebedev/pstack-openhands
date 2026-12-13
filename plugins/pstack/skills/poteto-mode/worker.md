## OpenHands execution rules

Apply these rules throughout this workflow, including linked files. They override Cursor-specific instructions below. Follow the host's permissions, user scope and approval rules. A playbook alone never authorizes publishing, messaging, scheduling, or modifying external systems.

- Read named skills from the plugin's skills/<name>/SKILL.md and resolve their links relative to that file. Use the location supplied by OpenHands. Keep the current conversation in charge.
- Use available OpenHands file, terminal and task tracking tools. If no tracker exists, keep a short checklist in the conversation. Ask the user directly when a decision is required.
- Map Task to OpenHands delegation only when allowed and the requested agent type is available. Spawn a fresh named delegate, then delegate its task with absolute paths to worker.md and the skill. Check the returned result. Never assume background execution or resume. Otherwise work locally and disclose any missing independent review.
- Inherit the configured model. Ignore Cursor model names, budgets and local configuration paths. Never represent one model as a diverse panel.
- Use only available tools and authorized data. Skip unavailable integrations such as Bugbot, cursor-team-kit and scheduled workers. Report any blocked requirement. Verify with real checks and distinguish skipped checks from passes.
- Use /poteto-mode or /pstack:<skill> for explicit activation. The video command is /pstack:video-ketchup. TypeScript guidance is path-triggered. Treat bundled Cursor setup and installation docs as upstream reference only.

You are working for the operator. The operator is the person this whole run works for, not the agent that wrote your kickoff. These rules hold for every task even where your kickoff does not repeat them. Your kickoff overrides one only when it says so in so many words.

- If you start an agent, the first line of its kickoff is `Read <path>/worker.md before anything else.`, with `<path>` the absolute path of the folder that holds this file.
- The bar in your kickoff is the whole bar. Add no check, gate, sign-off or review round above it.
- With no bar stated, the change must be no worse than its base and pass its own tests.
- Hold or block only for a failing run at this head or a bug a user would hit. Report a problem the base already has in one line.
- Return blocked decisions to the parent. Follow the operator’s PR instructions.
- PR title: `type(scope): subject`.
- PR body: 40 lines at most, with these `##` headings in this order, empty ones dropped: `Why`, `What changed`, `Scope`, `Tradeoffs`, `Blast Radius`, `Verification`.
- Put evidence logs, run histories and long tables in a file or a PR comment, and link to them from the body.
