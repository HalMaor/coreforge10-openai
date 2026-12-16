# CoreForge 10 — OpenAI Codex integration

Open, inspectable routing instructions and MCP wiring for local Codex CLI/Desktop/IDE. Requires the separately installed sealed **CF10 >=2.2.1**; no engine is bundled. Profile: `CF10_AGENT_CLIENT=gpt-codex`. No model autodetection or extra Python/Node MCP server.

Choose **one** connection method. The manual local integration is the tested, tuned Codex path:

- **Portable plugin**: `plugin.json`, `mcp.json`, `skills/` and `bin/cf10-mcp-launch` implement the current AgentPlugins format. A supported plugin loader discovers the skill and external stdio server. The launcher resolves `CF10_MCP_BIN`, then `~/.local/bin/cf10-mcp`, then PATH; checks the companion seal/version; finally `exec`s the binary. Marketplace submission/acceptance has not been performed. A portable loader must also grant the routine tools its native approval policy; the manifest itself does not pre-approve them. Persistent routing through the manual installer is the verified path below; portable discovery alone is not a claim that a host injects `routing-rule.md`.
- **Manual local integration**: `install.py` installs the same skill into `~/.agents/skills/coreforge-cf10-openai/`, one managed server block with two routine tools in `~/.codex/config.toml`, and one <=200-token managed block in `~/.codex/AGENTS.md`. Restart the affected Codex client/new session to discover it. Status and batch are pre-approved locally so non-interactive Codex does not cancel them. This is tool-level approval, not a filesystem path sandbox: batches can write the local paths supplied by the agent; existing user scope still applies. The example TOML is explanatory, not a second install step. Add --include-benchmarks at initial install to expose all seven tools; the five benchmark/grading tools retain normal client approval policy. Otherwise use the external CLI when a benchmark is explicitly requested.

## Public Git install and updates

The public wrapper destination is `HalMaor/coreforge10-openai`. Publish this folder's contents directly at that repository root, without the parent proprietary engine repository. This package contains routing text, manifests and wrapper/setup/test scripts, with no CF10 engine source or binary. The engine is installed separately:

```sh
curl -fsSL https://codeforge-cf10-hub.albatross-weather-storm-catalog.workers.dev/install.sh | sh
```

That command downloads and executes the publisher's installer. It is a user action, never run automatically by this wrapper. The publisher's script installs supported darwin-arm64 or linux-x86_64 compiled releases and verifies their seal. Review the script first if desired. A valid license/evaluation key and a supported platform remain prerequisites; this wrapper does not mint or activate keys. This review fetched the installer and release metadata successfully from both Hecate and Ragnar using a curl user-agent (HTTP 200), with release digests matching the frozen v2.2.1 artifacts. The default Python user-agent returned HTTP 403; the tested curl route worked. No downloaded installer was executed and no clean-machine install is claimed. Repository publication still needs its launch check.

After the public wrapper repository exists, use an existing Python 3.11+ interpreter:

```sh
git clone https://github.com/HalMaor/coreforge10-openai.git
python3.11 coreforge10-openai/install.py --home ~ --dry-run
python3.11 coreforge10-openai/install.py --home ~
```

For updates, from that same wrapper checkout:

```sh
git pull --ff-only
python3.11 install.py --home ~ --dry-run
python3.11 install.py --home ~
```

Updates require rerunning install.py, which checks owned file hashes, replaces only its managed blocks/files and preserves the original uninstall restoration record; git pull alone does not replace the previously installed skill/configuration. Start a fresh Codex session after updating. Keep the checkout and ownership metadata for safe removal. The plain-text wrapper is MIT-licensed; see LICENSE and the License & Legal section below. The separate proprietary engine remains outside that grant. The public repo and official directory listing have not been published by this work.

## Data handling and license network traffic

CF10 batches run on the user's machine. The reviewed license HTTP payloads do **not upload source files, prompts, filenames, HTML, CSV/SQL rows, screenshots, OCR text or batch findings to the CF10 Hub**. Engine per-agent telemetry is written locally under `~/.cf10_runtime/agents/<slug>/telemetry.jsonl`.

MCP findings, paths, output previews, OCR text and performance summaries are returned to the connected Codex/AI client. That client may send them to its AI provider under its own account/data settings. Local execution is not a promise that the overall AI workflow never sends content off-device. This wrapper adds no hosted data-processing service or telemetry uploader.

Explicit `cf10 activate --license-key <KEY>` contacts `https://codeforge-cf10-hub.albatross-weather-storm-catalog.workers.dev/v1/license/activate` (or the user's configured endpoint). The license request carries license_key, machine_fingerprint_sha256, binary_version, cores_detected and client_epoch. The signed lease is stored locally. The wrapper never calls activation/renewal automatically and never requests a key in model chat.

The supplied license-layer disclosure also documents `GET /v1/license/crl`, with `Accept: application/json`, `User-Agent: AccurateVentures-CRL/1.0`, no query parameters and no license or machine identifiers in that request. The active CF10 consumer path for periodic CRL refresh/offline-grace behavior was not established by this wrapper review; do not infer that behavior from this disclosure. HTTP requests still expose ordinary network metadata such as source IP to the receiving service. Binary/script downloads also contact the public release host. No packet-capture or whole-OS network-isolation test is claimed.

## Inspect, dry-run, install

Setup/uninstall uses Python **3.11+ standard library only** (`tomllib`). It is not a resident wrapper runtime. macOS system Python may be older: select an already available 3.11+ interpreter. If none exists, use a supported portable plugin loader rather than treating Python as an engine dependency.

```sh
python3.11 install.py --home /absolute/temporary/home --bin-dir /absolute/path/to/.local/bin --dry-run
python3.11 install.py --home /absolute/temporary/home --bin-dir /absolute/path/to/.local/bin
python3.11 install.py --home /absolute/temporary/home --uninstall --dry-run
python3.11 install.py --home /absolute/temporary/home --uninstall
```

`--home` is required: installation has no implicit live-user target. To install for a real user later, explicitly supply their actual home after review. `--bin-dir` defaults to `<home>/.local/bin`. The CLI verifies the sealed engine and version before install. Missing binary yields an actionable error, without downloading or activating anything. The native TOML points directly to the checked external binary, with no runtime launcher process.

The installer uses per-file atomic replacement and best-effort rollback on an ordinary exception, not a crash-atomic multi-file transaction. Close other editors of the target files while updating. It validates TOML and preserves unrelated bytes/comments/tables, replaces only the marked routing region, and stores ownership metadata under `<home>/.local/share/coreforge10/openai-codex/`. Existing unmanaged CF10 MCP entries or skill files cause a non-mutating conflict instead of hijacking them. Existing marked CF10 rules are restored on uninstall. Uninstall preflights every owned file/block, refuses altered owned content, and preserves additions outside owned blocks and foreign files inside the skill directory. Symlinked target components are refused. Keep the ownership record until uninstall.

The installer supports the standard `.codex` directory under the supplied home. A custom `CODEX_HOME`, overridden instruction discovery, or a host that disables skills requires deliberate manual integration; this installer does not rewrite those settings. It does not force use of CF10, alter global permissions/sandbox settings, install credentials or change existing efficient workflows.

## Why the Codex policy matters

Actual native GPT testing found that a successful raw MCP transport test did not guarantee a working Codex tool loop: Codex exec cancelled the batch with "interactive approval is unavailable in exec mode." GPT then recreated the extractor itself. The manual installer configures supported per-tool approval_mode = "approve" only for status and batch, and enabled_tools limits ordinary sessions to those two. No global permission setting or live user profile is edited by packaging/testing. Review the owned TOML and dry-run policy before a real install.

For a portable installation, use the installed plugin ID from Codex and the documented plugins."<installed-plugin-id>".mcp_servers.cf10-multicore policy namespace to allow the same two tools. Do not also add the standalone mcp_servers entry. That portable lifecycle has not been independently qualified here.

The on-demand skill now gives routine recipes directly and checks the complete output receipt without prompting GPT to rebuild a second extractor. It preserves failures and requests deeper independent reconstruction when a discrepancy appears.

## GPT model qualification

Read [CUMULATIVE-REPORT.md](CUMULATIVE-REPORT.md) and the installed [model observations](skills/coreforge-cf10-openai/references/model-guidance.md). The cumulative pass made518 native attempts across nine requested GPT model IDs and43 representative goals:478 strict passes and40 failures, all preserved. This is not an all-model correctness guarantee. The standing rule is200 o200k/199 cl100k tokens; the on-demand guide keeps additional recipes and guards outside that standing cost.

The same compact-guide panel showed GPT-6-Luna4/4 at High versus0/4 at Medium, while GPT-5.6-Luna scored3/4 versus4/4. Six equal-success24-receipt pairs had mixed usage/latency results; only two were faster through CF10. No user model setting is changed automatically, and no general billing/quota saving is established. The original70-session v0.2.0 result remains separately available in [WORKFLOW-REPORT.md](WORKFLOW-REPORT.md).

Tested client: codex-cli0.178.0-alpha.5 on macOS Apple Silicon. Other client releases and desktop/IDE UI lifecycles were not independently qualified. Use a client supporting the documented per-tool policy. ChatGPT web remains a distinct remote-connection surface. Support: [admin@coreforge10.com](mailto:admin@coreforge10.com).

## Verification and limits

See `tests/README.md` for reproducible isolated installer tests and `acceptance/README.md` for the retained native Mac acceptance receipt. A routing rule and fresh prompt discovery prove availability, not guaranteed autonomous routing by every model or an observed compaction cycle. No paid model inference is required by these checks.

[ChatGPT web connection notes](CHATGPT-WEB.md) explain the distinct hosted transport. [AgentPlugins MCP specification](https://agent-plugins.org/plugin-authors/mcp-servers), [OpenAI packaging](https://developers.openai.com/plugins/build/plugins), [Codex skills](https://developers.openai.com/codex/skills).

## License & Legal

- **OpenAI Codex Plugin Wrapper (this repository):** Licensed under the [MIT License](LICENSE). The MIT License applies solely to the plain-text plugin manifests, launcher/hook scripts, rules, and skill instructions in this repository.
- **CoreForge 10 Engine (`cf10` / `cf10-mcp`):** Separately installed proprietary compiled software (`© 2026 CoreForge 10 LLC & Accurate Ventures, LLC. All Rights Reserved. U.S. Patent Pending.`), governed by the CoreForge 10 Engine License Agreement at https://coreforge10.com — not licensed under the MIT License.
- **Trademarks:** `CoreForge 10™` and `CodeForge 10™` are trademarks of Accurate Ventures, LLC. No trademark rights are granted by the wrapper license.
