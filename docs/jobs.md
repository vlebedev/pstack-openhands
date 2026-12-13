# Background runs, resumption and one-time scheduling

The standalone launcher runs one local SDK conversation per process on macOS or Linux. It uses the same workspace selection, plugin, task routes and 40-iteration parent limit as foreground runs. Delegated tasks still block their parent. The entire conversation can now run independently of the terminal.

These commands execute on your machine with your shell permissions and configured provider access. Runs can incur model charges. Plan a bounded task with concrete checks. The launcher tells the agent to report external steps that lack authorization. This instruction does not enforce a sandbox. Only use trusted workspaces and plugins.

## Start and inspect

In bash or zsh, from the adapter checkout, select a workspace with [configured profiles](profiles.md).

```sh
pstack=(uv run tools/pstack.py --workspace /absolute/path/to/project)
"${pstack[@]}" run --background '/poteto-mode Run the tests and summarize failures. Do not edit files.'
"${pstack[@]}" status
"${pstack[@]}" status SESSION_ID
```

Replace SESSION_ID with the printed ID. The launcher prints a private log path for detached runs. Follow it with `tail -f` or read a finished conversation with `recall --session SESSION_ID`. A successful launch means the worker started. Check status and the actual test evidence before accepting the result. A finished session may report failing checks.

Use `--delegate` for typed workers. With [Maximum Rigor](maximum-rigor.md), add `--task bug-fix` or another route to pin a worker. The launcher serializes work by resolved workspace. If the workspace is busy when a job starts, the new job fails. Use separate worktrees for parallel work.

## Pause or resume

```sh
"${pstack[@]}" pause SESSION_ID
"${pstack[@]}" status SESSION_ID
"${pstack[@]}" resume SESSION_ID --background
"${pstack[@]}" resume SESSION_ID 'Explain the remaining test failures.'
```

Pause is cooperative. Allow the current SDK step to finish and check for paused status. A task can finish before the request takes effect. A pause does not terminate an in-flight command or undo edits. A paused conversation can continue without repeating its original message. For a finished session supply a follow-up message. Omit --background for a foreground continuation.

Resume reuses the session ID, workspace, delegation choice and task route. A new message starts a new verification window. Old verification results cannot satisfy a new request. The launcher refuses missing checkpoints, workspace mismatches and changed workspace role selections. Restore the original selection or start a new conversation. Provider settings behind a saved name can still change. Older SDK conversations created without job metadata remain available through recall, with no automatic resumption.

## Schedule a single run

Choose a future time with an explicit offset or Z for UTC. The first command previews the schedule. Adding --save starts the local timer.

```sh
"${pstack[@]}" schedule --at '2030-05-01T09:00:00+02:00' 'Run the test suite and report failures.'
"${pstack[@]}" schedule --at '2030-05-01T09:00:00+02:00' --save 'Run the test suite and report failures.'
"${pstack[@]}" cancel SESSION_ID
```

Cancel applies to scheduled or starting jobs. Use pause once running. The timer runs in a detached local process and may start late after sleep. Keep the workspace, Python environment, plugin and profile selection available. No recurring service, login agent, cloud automation or reboot recovery is installed. If a worker disappears, status reports interrupted. Check the output and working tree before manually starting new work. There is no automatic retry.

## Storage and testing

The launcher keeps job metadata, prompts and background output under `~/.openhands/pstack/<workspace-hash>/jobs/<session-id>/` and SDK checkpoints under the adjacent logs directory. Keep these private. The foreground and background launch paths share an exclusive lock. Status uses the worker's lock to detect process loss without signaling a stored process ID.

Run `uv run --python 3.12 tests/test_jobs.py` to test in disposable workspaces with temporary profiles and an HTTP model fixture on loopback. This exercises SDK persistence, a tool step, separate processes and real timers without provider calls.
