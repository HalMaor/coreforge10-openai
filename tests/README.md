# Isolated tests

Run on a non-production workbench with Python 3.11+ and an existing sealed CF10 >=2.2.1:

```sh
CF10_TEST_BIN_DIR=/absolute/native/bin python3.11 tests/test_installer.py
```

Every install targets a generated temporary home. Tests cover dry-run, full byte restoration, post-install foreign edits, idempotence, conflicting entries, modified owned files, malformed TOML/markers, symlink escape, missing binaries and launcher diagnostics. No live agent config is changed. Native Mac acceptance uses `tests/run_mac_acceptance.py` separately; it requires an existing `tiktoken` environment and the frozen Harness v2.1 fixture directory. It does not call a paid model or run the full benchmark suite.

Actual-model workflow probes are separate from transport acceptance. run_gpt_workflow_probes.py is a maintainer-only Mac/native-Codex experiment using the retained fixture tree and existing authentication; it consumes model usage. Full logs stay on Ragnar. Do not run it as an install step. It records residual global-instruction uncertainty, diagnostic single pairs, native input/cached/output counts, actual routes, failures and complete-sink accuracy. Earlier raw transport acceptance alone did not test Codex's approval policy.

Broad-use maintainers: generate_broad_fixtures.py and generate_scale_receipts.py create synthetic inputs and hidden golden manifests on Ragnar using its existing Pillow/font. They are not install/runtime dependencies. run_gpt_broad_use_probes.py stages only bounded read-only input data into a temporary Mac directory; it excludes all golden metadata, runs the native authenticated client, and stores full results on Ragnar. This consumes model usage. summarize_gpt_workflow_runs.py independently recomputes retained native arithmetic. Do not run these during normal plugin installation.

## Cumulative v0.3.0 checks

The final package includes 17 installer checks, eight mocked orchestration checks and three contract-reference helper checks. `run_final_package_validation.py` verifies the current six installed skill files, exact bytes, legal metadata, owned-file removal, foreign-file preservation and two fresh sandbox instruction renders. It makes no paid model calls. Its native Mac prerequisites and explicit temporary paths are maintainer-only; use its argument help before running.

`run_cumulative_contract_checks.py` exercises the existing sealed engine against bounded synthetic fixtures, including arbitrary CSV/SQLite parity, structured log rules, document chunks, hidden files and input caps. The recorded Apple SQLite 3.51 read-only compatibility failures remain visible; the two relevant cases were separately qualified with an existing Python 3.13 / SQLite 3.54.1 reader. Ordinary installation does not execute this script or create databases.

`run_gpt_broad_use_probes.py` supports an explicit model list, resume and reasoning effort. It consumes authenticated native-model usage and must not be run as an install or smoke-test step. `summarize_gpt_cross_model_runs.py` reconciles retained cohorts, strict failures, matched task-prompt hashes and native usage. The cumulative report preserves all 518 attempts (478 PASS / 40 FAIL); the old 70-session report remains separate. Do not rerun model jobs solely to obtain a better-looking result.
