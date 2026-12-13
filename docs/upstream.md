# Maintaining the OpenHands distribution

[upstream.json](../upstream.json) identifies Lauren Tan's source commit and its plugin version. [VERSION](../VERSION) is the independent OpenHands distribution version. We started at 0.1.0 for this preview. Change VERSION deliberately when preparing a release, then regenerate. Sync never increments it or publishes a release.

## Local review

Run from the checkout with GitHub CLI authenticated and Python 3.12 or later.

```sh
python3 tools/sync.py
```

The preview resolves cursor/plugins main to an immutable commit and compares the Git tree IDs for pstack. Equal trees skip both downloads. Different trees trigger a comparison of both upstream directories, even if the upstream version is unchanged. The generator builds in a temporary directory. The preview leaves the checkout alone.

Review the comparison and warnings before applying. The scan highlights new tool-like words, Cursor paths, slash commands, scripts, metadata and removals. It can miss changes in meaning and can flag ordinary words. Check the original diff as well as the generated files, especially replaced setup instructions and removed platform defaults.

```sh
git switch -c update-pstack
python3 tools/sync.py --apply
git add -A -- upstream.json plugins/pstack
git diff --cached --stat
git diff --cached -- upstream.json plugins/pstack
python3 tools/generate.py --check
python3 -m unittest discover -s tests -p test_sync.py
uv run --python 3.12 tests/test_plugin.py
```

Apply resolves main again. Confirm the reported SHA still matches the intended candidate. It refuses pending Git changes in the pin and generated tree. Keep local files outside plugins/pstack because generation replaces that directory. A missing transformation anchor stops generation before installation. Review changes in tools/generate.py or adapter/ when the upstream structure changes. New skills or agents require review of the expected inventory in tests/test_plugin.py.

For behavior changes, run the [live fixture](orchestration.md) after reviewing the updated prompts. CI exercises SDK activation and the bug-fix playbook without running a model, shell commands from the upstream bundle or a delegated conversation.

## GitHub Actions

Once published to main, [Review upstream pstack](../.github/workflows/sync.yml) runs daily at 06:23 UTC and supports manual dispatch on main. Unchanged trees leave a short status report. For a change, download the upstream-review artifact within 14 days. It contains review.txt and a binary-capable pstack.patch. A build failure can leave only the report. A patch is uploaded before verification to help diagnose failures. Check the run result before using it.

From a clean branch based on the run's source commit, use `git apply --index /path/to/pstack.patch` in place of the local apply and stage commands above. Review and test as usual.

By default the workflow only produces artifacts. To opt in to draft pull requests, enable GitHub Actions pull request creation in repository settings and set the repository variable PSTACK_OPEN_PRS to true. The separate write job runs only after successful candidate validation. It maintains the automation/pstack-upstream branch. Reserve that branch for generated changes. No automatic merge or release is configured.

[Verify plugin](../.github/workflows/ci.yml) checks pull requests, pushes to main and manual runs. It rebuilds from the recorded SHA and fails on changed bytes, missing or added files, or a changed executable bit. It also runs the offline sync suite and SDK tests. The scheduled workflow runs candidate validation itself so it can check a proposal before opening a PR.
