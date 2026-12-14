# Profiles, review panels and conversation history

The local launcher uses OpenHands SDK 1.69.0. It leaves the Agent Canvas server and your existing SDK profiles unchanged. Run it from the adapter checkout with an absolute project path. These shell examples use an array in zsh or bash.

```sh
pstack=(uv run tools/pstack.py --workspace /absolute/path/to/project)
"${pstack[@]}" setup
```

For task-specific workers and the three-provider review panel, see [Maximum Rigor](maximum-rigor.md).

## Encrypted profiles

The launcher uses the SDK to decrypt credentials in memory. It uses `OH_SECRET_KEY` when set, otherwise it looks for `agent-canvas/secret-key.txt` under the SDK persistence directory (normally `~/.openhands`). A missing or incorrect key blocks an encrypted profile API key before the provider call. If decryption fails, check that the launcher uses the same persistence directory and secret key as Canvas. Keep that key private. Plain SDK profiles still work without Canvas.

## Select roles manually

Use profile names listed by setup. The primary handles the conversation and optional history analysis. With delegation enabled, poteto-agent uses the worker profile or inherits the primary. Other plugin delegates inherit the primary. The provider and reasoning settings come from the SDK profiles.

```sh
"${pstack[@]}" setup --primary PRIMARY --worker WORKER --reviewer FIRST --reviewer SECOND
```

The default is a preview. Append `--probe` to make one text request per distinct profile and an additional tool-call request for each distinct primary or worker profile. The probe checks a finish call without executing it. It cannot guarantee success for larger tasks. Append `--save` to replace the entire workspace selection. A failed probe stops the save. To return to a primary-only selection, use `setup --primary PRIMARY --save`.

Profile names and any task routes go into `~/.openhands/pstack/<hash>/roles.json`. The hash uses the resolved workspace path. Separate worktrees have separate settings. Moving a workspace changes the hash. The SDK registry is global to a process, so the launcher starts one conversation per invocation.

## Run a task

```sh
"${pstack[@]}" run '/poteto-mode Explain the existing test failures.'
"${pstack[@]}" run --delegate '/poteto-mode Ask a poteto-agent to verify the fix.'
```

Run makes real model calls and grants local terminal and editor tools. Use a workspace you trust. Delegation is off by default. The parent has a 40-iteration limit. This command creates a new conversation and prints its session ID. See [jobs](jobs.md) for background execution and resuming that session. The SDK persists private logs under the workspace state directory in logs/. Those logs can contain messages, code and tool output. They stay outside the Git checkout.

## Request independent reviews

Choose two or three reviewers at setup, or omit reviewers entirely. To try two perspectives with a single profile, specify its name twice. Each reviewer gets a separate tool-free request containing only its instructions and the same brief. The calls run sequentially. No reviewer sees a previous verdict. Reviewers focus on correctness, regression coverage and optionally maintainability.

```sh
"${pstack[@]}" panel < reviewed-brief.txt
```

Review the brief before sending it to all selected providers. The limit is 48,000 characters. JSON output includes the configured model for each seat and the number of distinct successful model identifiers after removing provider prefixes. Two aliases can still point to one model. A failed seat leaves other reviews visible and exits nonzero. Completion means all reviewers answered. It says nothing about whether a change is safe to ship. Compare findings with the actual diff and verify them before acting.

## Recall and reflect

```sh
"${pstack[@]}" recall
"${pstack[@]}" recall --session SESSION_ID --analyze
"${pstack[@]}" reflect --session SESSION_ID --analyze
```

Both commands preview the same local excerpt by default. Without a session ID the launcher selects the finished conversation with the newest final event in this workspace. Supply `--history /path/to/sdk/logs` for an existing SDK persistence root containing session directories. The recorded working directory must match the resolved workspace even for an explicit session ID.

The excerpt includes the last 100 events at most, visible user and agent text, activated skill names, terminal exit codes and task status. The limit is 1,800 characters per message and 24,000 characters overall. It excludes raw tool output and system prompts. Messages can still contain sensitive text. Preview the selection before using `--analyze`, which sends the excerpt to the primary model. Recall summarizes progress and open work. Reflect proposes durable changes for approval. Neither command edits skills or writes memory files.

The plugin skills also work in an existing conversation without the launcher. In that case they use the visible conversation and host capabilities. The standalone CLI supplies workspace settings, independent reviews and persisted history.

## Verification

Run `uv run --python 3.12 tests/test_roles.py` for offline tests. The original single-model fixture covered delegation, recall and reflection. The Maximum Rigor release check also exercised eight live text responses and seven finish-tool calls. All three panel reviewers independently identified the missing empty-input case in a synthetic Python function. Failed-seat isolation was tested offline. A [separate live feature check](maximum-rigor.md#live-feature-check) exercised cross-provider delegation and review together.
