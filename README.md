# pstack-openhands

Independent OpenHands adapter for [Lauren Tan's pstack](https://github.com/cursor/plugins/tree/main/pstack). The first increment packages 60 skills and two agent definitions. It targets the OpenHands Python SDK. See [the plan](docs/plan.md) for milestones and decisions.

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

## Scope

This is a preview. Tests cover the SDK loader and prompt injection. Real model behavior, delegated execution, Agent Canvas and other backends remain unverified. The adapter inherits the active model and supplies local fallbacks. Some upstream playbooks and guides still refer to Cursor-specific tools, paths and services. Model panels, persistent setup, transcript integration, scheduled runs and Cursor automations are outside this increment. Review bundled scripts before running them.

## Rebuild or update

Use Python 3.12 or newer, GitHub CLI with access to the public source repository, and uv for the SDK tests. Run from the repository root.

```sh
python3 tools/generate.py --check
uv run tests/test_plugin.py
```

To update, review upstream changes under pstack, then edit the full commit SHA and version in [upstream.json](upstream.json). Run `python3 tools/generate.py` to replace the entire generated directory. Repeat both checks and inspect the diff, including executable files and prompt changes. The generator downloads the pinned archive through the GitHub API. It never runs upstream scripts. Change [adapter](adapter) or [the generator](tools/generate.py) for local adaptations.

## Credits

[Lauren Tan's original plugin](https://github.com/cursor/plugins/tree/67f6abcbeaa4b549c30f7fd7074424b3f747dcab/pstack) retains its [MIT license](plugins/pstack/LICENSE). The [adapter license](LICENSE) is MIT. [Michael Denyer's pstack-claude](https://github.com/michael-denyer/pstack-claude) inspired the generation and maintenance approach.
