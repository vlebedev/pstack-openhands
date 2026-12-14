# Design and implementation plan

## Decision

Maintain a small independent plugin in vlebedev/pstack-openhands. Lauren Tan's cursor/plugins repository, directory pstack, is the only workflow source. Michael Denyer's pstack-claude inspired the pin, mapping and generation strategy. We do not import his policy changes, tools, extra skills or release cycle. Keep OpenHands core unchanged.

A user should be able to attach the plugin to a conversation and invoke poteto-mode to plan, implement and verify work. Preserve upstream principles, playbooks, references, scripts and author credit. Keep local policy in adapter/ and narrowly scoped transformations in tools/. Commit the generated distribution so installation needs no build. It contains the upstream MIT license. The root license covers our adapter.

## Increments and acceptance criteria

1. Package and activate. Fetch one immutable source revision, build plugins/pstack deterministically, expose explicit skill triggers and both agent definitions. Test discovery, message injection, ordinary messages, license and drift. Use the current model and local checks. No automatic session activation.
2. Exercise orchestration. Run a bounded repository task in a real OpenHands conversation. Verify planning, skill lookup, task tracking, a typed delegate reading worker.md, observable test evidence and a failed verification. Test a backend with delegation disabled too. Record backend differences before adding optional routing hooks.
3. Automate updates. Compare the pinned commit to changes under pstack only. Propose a reviewed pin and generated diff, run fresh generation and SDK tests in CI, flag new platform primitives and test a representative task. Never auto-merge prompts or executable changes. Keep release version separate from upstream version.
4. Add model profiles and independent panel reviews after testing provider capabilities. Adapt setup, recall and reflect to scoped OpenHands configuration and conversation history. Preserve user control over writes.
4.1. Route task types through the Maximum Rigor preset with a dedicated verification worker.
5. Evaluate background workers, resume and scheduled runs separately. Require explicit authorization for external actions. Document omissions for Cursor-only services and external plugin dependencies.

## Checkpoint

Increment 1 complete locally. Pin 0.15.51 loads 60 skills and two agents with SDK 1.69.0. All 59 namespaced commands inject exactly one skill. The remaining skill uses the native TypeScript path trigger. The short /poteto-mode alias also works. Fresh generation matches the distribution.

Increment 2 complete locally. See [observations and limitations](orchestration.md). The standalone SDK passed both typed and solo runs. Agent Canvas passed solo but its worker failed with the streaming-only provider. Keep automatic routing off.

Increment 3 complete locally. The [maintenance guide](upstream.md) covers sync, CI and the optional draft PR job. Replayed the 0.15.50 to 0.15.51 update, applied the binary patch in a clean worktree and confirmed a fresh build matched. Deliberate content and executable drift failed verification. The live solo task passed. Both workflow files passed actionlint. Hosted Actions and PR creation have not run. The current upstream tree matches the pin.

Increment 4 complete locally. [Standalone launcher](profiles.md) supports per-workspace primary, worker and reviewer profiles, explicit probes and saves, independent panel calls, and scoped history previews with optional recall or reflection. The single available profile passed both probes, typed delegation, two independent reviews, recall and reflect on a test workspace. Separate model IDs were tested offline only.

Increment 4.1 complete locally. The [Maximum Rigor preset](maximum-rigor.md) uses eight SDK profiles and nine named task routes. Local checks instantiated each worker and confirmed the configured models and reasoning levels.

Increment 5 complete locally. The [job guide](jobs.md) covers background launcher processes, status, pause, SDK resumption and opt-in one-time scheduling. An isolated local HTTP fixture exercised the real SDK and subprocesses. All 28 tests passed. No real project jobs or recurring services were enabled. Timers require a surviving local process. Sessions created before job metadata was added are recall-only. All five planned increments are complete locally. See README.md for commands and limitations. After a context reset, inspect git status and rerun the acceptance checks before continuing. Keep changes local until publication is requested.

## Release 0.1.0

The standalone launcher now loads Canvas-encrypted profile keys through the SDK. On 2026-12-14 all eight Maximum Rigor text probes and all seven agent tool probes passed. The live panel returned three distinct model IDs and all reviewers caught the synthetic empty-input bug. No project files were supplied to the panel. All 30 offline tests passed, as did Ruff, actionlint and the 629-file generation check. The [live feature run](maximum-rigor.md#live-feature-check) passed delegation, independent verification and a separate three-provider review. Hosted CI passed and v0.1.0 was published.

## 0.1.1 Agent Canvas

The generated [Canvas integration](canvas.md) adds local stdio MCP tools for workspace setup, routed SDK workers and the review panel. Keep the parent conversation and primary model under user control. The child uses SDK 1.69.0's resolved MCP flag to prevent recursion. Recheck this internal API on SDK upgrades. Programmatic CLI task registration remains separate. The upstream pin stays at 0.15.51.

For future changes run `uv run --python 3.12 tests/test_canvas.py` alongside the existing acceptance checks. Test through a fresh native OpenHands conversation in a disposable workspace. Inspect tool observations for the actual models, terminal results and individual reviewer verdicts. Keep logs and profile state outside Git.
