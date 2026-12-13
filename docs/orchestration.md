# Orchestration smoke test

## Reproduce locally

Use Python 3.12+, Git, tmux, uv and a working local OpenHands SDK model profile. From the repository root run each command once, replacing PROFILE with your profile name.

```sh
uv run tests/live.py PROFILE solo
uv run tests/live.py PROFILE typed
```

Each command makes real model calls and runs local terminal tools with your user permissions. The temporary Git repository isolates project files but provides no operating system sandbox. The script prints its temporary directory and leaves the local conversation logs there for inspection. Treat these logs as private. The parent has a 22-iteration limit. A delegation runs its own conversation.

The fixture asks the model to fix an empty input crash in a range calculation. One test covers an empty list, the other a list spanning negative and positive values. The prompt requests a plan, principle lookup, tests before and after, and one read-only reviewer when available. This tests following explicit instructions. It does not measure spontaneous delegation.

The runner checks the test file for changes and reruns the suite outside the conversation. The [event checker](../tests/evidence.py) checks the activated skill, the principle text read from disk, tracker updates, failure followed by success, and the typed worker's first read and separate test run. It uses unittest's own summary because a shell command may also run other checks. Review the final message for accurate reporting. A worker asked to be read-only still has terminal and editor access.

## Observed on 2026-12-13

| Execution path | Evidence |
| --- | --- |
| Standalone SDK 1.69.0, task tool enabled | Four tracker updates. Empty input raised ValueError before the edit. Both tests passed after the edit. One completed poteto-agent task. The worker opened worker.md first, then read poteto-mode and reran both tests successfully. |
| Same SDK, task tool omitted | Four tracker updates, same failing and passing tests. No delegation. The final response disclosed the skipped review. |
| Local Agent Canvas server, task tool omitted | Both tests passed after the edit. The agent reported local verification only. |
| Local Agent Canvas server, task tool enabled | The parent passed the tests. The typed worker failed before its first read with “Stream must be set to true”. The parent reported the missing review. |

The standalone typed run recovered from a terminal reset by repeating the interrupted check. Both standalone fixtures passed an additional run outside OpenHands. A single small fixture gives no coverage of larger repositories, multiple providers or unattended work.

## Why the SDK runner differs

Passing a local PluginSource to Conversation registers the plugin agents. Calling add_skills_to alone only supplies the skills. The agent definitions explicitly request terminal and file_editor. The parent needs these tools too, plus task_tool_set for delegation. The SDK task tool blocks and uses subagent_type. The worker has no task tool.

The [SDK task manager](https://github.com/OpenHands/software-agent-sdk/blob/5faef1d/openhands-tools/openhands/tools/task/manager.py) copies the worker model with streaming disabled. The tested subscription requires streaming. [adapter/runtime.py](../adapter/runtime.py) preserves streaming for profiles that require it when constructing a standalone SDK agent. Normal profiles retain SDK behavior. Retest this workaround on SDK upgrades and remove it when the SDK handles the requirement.

A plugin manifest cannot replace the server's model class. The local SDK helper has no effect on Agent Canvas. On the affected server, use local checks and report the skipped review. No global profile or server changes are required.
