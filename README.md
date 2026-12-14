# pstack-openhands

Independent OpenHands adapter for [Lauren Tan's pstack](https://github.com/cursor/plugins/tree/main/pstack). The plugin packages 60 skills and two agent definitions. It targets the OpenHands Python SDK. See [the plan](docs/plan.md) for milestones and decisions.

## Agent Canvas

[Install the plugin and configure Maximum Rigor in chat](docs/canvas.md). Select the native OpenHands agent and Astra Medium. Use `/pstack:setup-pstack` to enable the preset for your workspace, then `/poteto-mode` for routed work, verification and authorized reviews. The local MCP server requires `uv`. Workers have shell access and can incur provider charges.

## Try it locally

From the repository root, run `uv run tests/test_plugin.py`. This uses OpenHands SDK 1.69.0 and exercises prompt injection without calling a model. To attach the skills to an existing SDK agent before creating a conversation, use the following code.

```python
from pathlib import Path
from openhands.sdk.plugin import Plugin

plugin = Plugin.load(Path("plugins/pstack").resolve())
context = plugin.add_skills_to(agent.agent_context)
agent = agent.model_copy(update={"agent_context": context})
```

Keep the plugin files accessible to the agent at the same path. Attaching skills this way can override existing skills with matching names. It does not register delegates or add the delegation tool.

Try these messages in the new conversation.

- `/poteto-mode Find the cause of the failing test and verify the smallest fix.`
- `/pstack:tdd Add a regression test for the empty input case.`
- `/pstack:setup-pstack Explain which model is used.`

The SDK matches these tokens anywhere in a message. Use `/pstack:<skill-directory>` for the other skills, except for `ketchup-video`, which uses `/pstack:video-ketchup` to avoid matching `/pstack:ketchup`. TypeScript guidance activates on file access to .ts and .tsx files. There is no session startup hook.

## Standalone launcher

Run `uv run tools/pstack.py setup` to list available OpenHands SDK profiles. Specify `--workspace /absolute/path/to/project` before the command to target another project. The [launcher guide](docs/profiles.md) covers scoped role selection, independent reviews and conversation history. Setup previews changes unless you pass `--save`.

### Maximum Rigor

The [Maximum Rigor preset](docs/maximum-rigor.md) maps nine task types to dedicated workers, including Neon verification. Preview the selection with `uv run tools/pstack.py setup --preset maximum-rigor`. Save it per workspace with `--save`. Task routing requires `run --delegate`. Provider calls may incur charges.

## Delegation

For a local SDK conversation with typed workers, install openhands-sdk and openhands-tools 1.69.0 and run from this checkout. Supply a configured SDK profile name and an existing workspace.

```python
from pathlib import Path
from openhands.sdk import Conversation
from openhands.sdk.plugin import PluginSource
from adapter.runtime import make_agent

conversation = Conversation(
    agent=make_agent("PROFILE", delegate=True),
    workspace="/absolute/path/to/project",
    plugins=[PluginSource(source=str(Path("plugins/pstack").resolve()))],
)
```

This opt-in helper enables terminal, editor, tracker and blocking task tools. It disables automatic loading of unrelated skills. Omit delegate=True for local-only execution. Use the [live test guide](docs/orchestration.md) to reproduce both paths.

## Background jobs

Use `uv run tools/pstack.py run --background 'YOUR TASK'` from a configured workspace. Check `uv run tools/pstack.py status` for session IDs. The [job guide](docs/jobs.md) covers pause, resume, cancellation and one-time scheduling. Schedules are previews until saved.

## Scope

Standalone SDK delegation and local fallback passed a small live task. The built-in SDK task tool can fail with streaming-only providers. The Canvas integration uses separate SDK workers through MCP. Some upstream playbooks and guides still refer to Cursor-specific tools, paths and services. Local one-time scheduling is available. Recurring jobs and Cursor services remain outside this release. The standalone [Maximum Rigor panel](docs/maximum-rigor.md) passed a live synthetic review across OpenAI, Anthropic and Gemini. Review bundled scripts before running them.

## Rebuild or update

Use Python 3.12 or newer, GitHub CLI with access to the public source repository, and uv for the SDK tests. Run from the repository root.

```sh
python3 tools/generate.py --check
uv run tests/test_plugin.py
```

Preview changes with `python3 tools/sync.py`. Apply a candidate locally with `python3 tools/sync.py --apply`. Review the generated diff before merging. The [maintenance guide](docs/upstream.md) covers versioning, scheduled review artifacts, opt-in draft PRs and verification. The upstream pin and adapter release version are independent.

## Credits

[Lauren Tan's original plugin](https://github.com/cursor/plugins/tree/main/pstack) retains its [MIT license](plugins/pstack/LICENSE). The [adapter license](LICENSE) is MIT. [Michael Denyer's pstack-claude](https://github.com/michael-denyer/pstack-claude) inspired the generation and maintenance approach.
