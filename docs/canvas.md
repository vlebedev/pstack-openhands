# Maximum Rigor in Agent Canvas

Use the native OpenHands agent on a trusted local workspace. The parent stays in your chat and calls three tools from the plugin's stdio MCP server. You do not need to start the standalone launcher. This path targets OpenHands SDK and agent server 1.69.0. Other agents connected through ACP can have different plugin support.

## Install once

The backend needs `uv` on PATH, access to Python 3.12 and the [eight SDK profiles](maximum-rigor.md#routes) including the Opus panel profile. Installing the plugin enables a local Python process when OpenHands loads its tools. The first start may download dependencies. Review the plugin before installing.

For a local macOS Agent Canvas instance with the agent server on port 18000, use the following command. Substitute the actual server port for other installations.

```sh
curl -fsS http://localhost:18000/api/plugins/install \
  -H "X-Session-API-Key: $(cat ~/.openhands/agent-canvas/api-key.txt)" \
  -H 'Content-Type: application/json' \
  -d '{"source":"github:vlebedev/pstack-openhands","ref":"v0.1.1","repo_path":"plugins/pstack"}'
```

Check that the returned name is `pstack`, version is `0.1.1` and enabled is true. If a previous version is installed, inspect it first. Add `"force":true` only when you intend to replace it. Start a fresh conversation. The backend discovers enabled plugins for the local user.

## Work in chat

1. Choose **OpenHands** and **Astra 6.3 Medium** as the primary model. A plugin cannot replace the running parent model.
2. In your project, send `/pstack:setup-pstack Inspect Maximum Rigor and enable it for this workspace.` Review any missing profiles. Confirm that the tool returns `selected: true`. The selection uses the same local role file as the CLI and replaces the previous selection when saved. A different workspace path needs its own selection.
3. Ask for a bounded change. For example, in a synthetic project try the following message.

> /poteto-mode Add span(values) for a list of integers. Return max minus min or zero for empty input. Use Maximum Rigor. Delegate the feature, independently verify it and send only this synthetic diff and requirements to all three reviewers. Report the checks and verdicts.

Look for `pstack_setup`, two `pstack_worker` calls (feature then verify) and `pstack_panel`. The model chooses the route and sequence from instructions. Inspect the returned profiles, exit codes and reports. A successful tool call can still report failing tests. Check that the panel has three distinct successful model IDs and inspect disagreements. If tools are missing, check the agent type, plugin version, server PATH and MCP startup logs.

## Boundaries

- Workers run fresh local SDK conversations. The parent receives their reports through MCP. The workers do not appear as built-in task threads. This avoids the SDK 1.69 task manager forcing streaming off. Child sessions have no MCP tools or further delegation. The launcher also keeps its own routing separate from MCP.
- Use trusted projects only. The workspace argument selects a working directory. It is not a sandbox. Approving a worker authorizes local commands under your account without separate Canvas approval for each child action. The verifier has terminal access and instructions to avoid writes. Shell access can still modify files.
- Workers can send their task and accessed content to their assigned provider. The panel receives the supplied brief and instructions only. Review the data before authorizing sharing with OpenAI, Anthropic and Gemini. Usage can incur charges.
- Each worker is limited to 32 iterations. SDK MCP calls normally time out after 300 seconds. Split long tasks and check the working tree after interruptions before retrying. The CLI remains available for [background jobs](jobs.md).
