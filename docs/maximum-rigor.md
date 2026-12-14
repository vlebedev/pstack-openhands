# Maximum Rigor

For the [Agent Canvas integration](canvas.md), select the primary in the OpenHands model picker. The standalone launcher keeps GPT-6.3 Astra Medium in charge. With delegation enabled, the orchestrator selects an SDK worker type for each part of the task. Each type has a fixed profile. Give the launcher an explicit task when you want to pin the worker yourself.

## Configure a workspace

From the adapter checkout, use an absolute project directory. These examples use bash or zsh.

```sh
pstack=(uv run tools/pstack.py --workspace /absolute/path/to/project)
"${pstack[@]}" setup --preset maximum-rigor
"${pstack[@]}" setup --preset maximum-rigor --save
```

The first command previews the mapping. The second replaces this workspace's role selection. The preset checks all eight profile names, provider/model identifiers and reasoning levels before saving. It stores a snapshot of the profile names and task routes outside the checkout. Rerun setup after editing provider profiles or changing the preset. An existing manual configuration still works. Use `setup --primary NAME --save` to switch to a single profile.

Add `--probe` to setup for a paid or subscription-backed capability check. This sends synthetic text to all eight profiles and a finish-tool request to the seven primary or worker profiles. A failed check prevents saving. Offline validation cannot establish provider availability, billing or tool support.

## Routes

| Task | SDK profile |
| --- | --- |
| Orchestration, recall and reflection | `gpt-6.3-astra-medium` |
| `architecture` including design | `gpt-6.3-astra-xhigh` |
| `feature` and default worker | `gpt-6.2-sol-high` |
| `bug-fix` | `gpt-6.2-sol-xhigh` |
| `refactor` | `gpt-6.3-astra-high` |
| `performance` | `gpt-6.2-sol-high` |
| `research` | `gpt-6.3-astra-medium` |
| `mechanical` | `gpt-6.2-sol-medium` |
| `writing` and `verify` | `gemini-4-neon-xhigh` |

## Use it

```sh
"${pstack[@]}" run --delegate '/poteto-mode Design the change and implement it.'
"${pstack[@]}" run --delegate --task bug-fix '/poteto-mode Fix the failing parser test.'
"${pstack[@]}" run --delegate --task verify '/poteto-mode Verify the parser fix against the regression test.'
"${pstack[@]}" panel < approved-review-brief.txt
```

Without `--delegate`, the primary works alone. With `--delegate`, the model selects from pstack-architecture, pstack-feature and the other typed workers. This selection is prompt-driven. In automatic mode a missing reviewer is reported when workers complete. Check the actual assignment and findings in the conversation.

With an explicit task, the launcher maps poteto-agent to that profile and requires a completed task observation. Feature, bug fix, refactoring, performance and mechanical assignments also require a completed pstack-verify task after the last completed worker. The verifier gets terminal access and instructions to avoid writes. Terminal access still allows writes. A completed report can contain failing tests or unresolved concerns. Read the findings before relying on them. Writing and verification both use Neon, so those calls share a model.

The separate panel sends the brief to Astra XHigh for correctness, Opus 5.5 XHigh for regressions and Neon XHigh for maintainability. Opus is reserved for this panel. Run the panel explicitly when the material can be shared with all three providers. Delegated tasks also send their prompts and accessed material to their assigned provider and may incur charges.

The standalone launcher registers typed tasks in its own process. Agent Canvas uses the same preset through the plugin’s MCP tools. See [profiles and history](profiles.md) for local state, model probes and the manual configuration path.

## Live feature check

On 2026-12-14 the standalone launcher at `fe6fd98` passed a live test in a disposable Git repository. The task specified a Python function returning the range of an integer list or zero for an empty list. Only the implementation and test files could change.

- With `run --delegate --task feature`, SDK session records confirmed Astra Medium orchestrated, Sol High implemented and Neon XHigh verified, in that order. Both task observations completed and the launcher exited successfully.
- Neon inspected the diff and reran all five unit tests successfully. The diff stayed unchanged. A separate check compared the result with sorted endpoints for all 3,906 lists of length zero through five over the values −10³⁰, −3, 0, 2 and 10³⁰.
- A separate `panel` invocation supplied only the requirements and verified diff. Astra, Opus and Neon approved with no material findings. The suggested all-identical input was covered by the additional check. Iterator support was outside the list contract. The tests passed again under Python 3.12.

This exercise used explicit routing and a separately invoked panel. It did not test automatic task selection or Agent Canvas delegation.
