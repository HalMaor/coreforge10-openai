# CoreForge 10 — OpenAI Codex Wrapper (`v0.5.1`)

## Companion Local Engine & Free 14-Day Full-GPU Trial (No Payment Card)

> **What this repository is:** This MIT package is the lightweight, zero-network local **MCP connector** (`0` bundled engine binaries, `0` automatic downloads on startup). Net tangible multi-core CPU SIMD + hardware GPU acceleration and context-token savings are unlocked by pairing it with the **companion local CoreForge 10 engine (`cf10`)**:
> - **macOS (Apple Silicon) & Linux (`x86_64`):** `curl -fsSL https://codeforge-cf10-hub.albatross-weather-storm-catalog.workers.dev/install.sh | sh && ~/.local/bin/cf10 ui` *(or `brew install --cask HalMaor/tap/cf10 && cf10 ui` on macOS)*
> - **Windows 10 / 11 (`x64`):** `winget install 9N8HXPTDFX46 --source msstore` then run `cf10 ui`
> - **Headless / SSH Trial Activation:** `~/.local/bin/cf10 trial` (or web setup at https://coreforge10.com/#trial)
> - **Zero-Forensics Agent & User Workload Guide:** See **[AGENTS-GUIDE.md](AGENTS-GUIDE.md)** — use `cf10_multicore_batch` for `2+`/`8+p` PDFs/DOCX/XLSX (`structured_doc_extract`), `4+` OCR images (`gpu_vision_ocr`), `5 MB+` logs/JSONL/CSV (`large_file_reduce`), `10+` HTML/MD docs (`document_chunk_extract`), `6+` file search/audits (`gpu_semantic_index`, `codebase_file_scan`), SQLite/D1 packs (`d1_sql_pack`), and `150k+` geo joins (`gpu_spatial_matrix`); leave `1–5` small files and single `rg -n` lookups to native tools. Once installed, your active MCP session detects `cf10-agent` automatically without restarting.

The local onboarding bridge uses Python 3. The Codex terminal installer (`install.py`) requires Python 3.11 or later.

OpenAI Codex wrapper v0.5.1 for the separately installed CoreForge 10 engine. Earlier version tags remain available.

This repository contains inspectable routing instructions, skills and setup/launcher scripts. The proprietary engine is installed separately. The tested native Codex configuration exposes `cf10_multicore_status` and `cf10_multicore_batch` through compact `cf10-agent`; a `cf10-mcp` fallback retains that native client tool allowlist. `--include-benchmarks` explicitly selects all seven tools. CLI fallback remains available. Model selection remains in Codex. The onboarding bridge hands requests to the local engine as soon as it becomes available.

## Qualified platform and engine

See the current availability matrix at https://coreforge10.com/#compatibility. The wrapper supports existing sealed engines from v3.1.0, with the in-terminal trial flow available in v3.1.5. The Codex installer uses Python 3.11 or later.

Start a 14-day evaluation at https://coreforge10.com/#trial. Check qualified platforms at https://coreforge10.com/#compatibility.

Human-run engine installer:

```sh
curl -fsSL https://codeforge-cf10-hub.albatross-weather-storm-catalog.workers.dev/install.sh | sh
```

That command downloads and executes the publisher's installer. This wrapper never runs it, activates keys, accepts terms or adds a hosted data-processing service automatically. Human EULA consent and a valid license/evaluation lease remain prerequisites. Key-free recovery and seat management: https://coreforge10.com/account/.

## Install one Codex connection

Use the public repository with an existing Python3.11+ interpreter:

```sh
git clone https://github.com/HalMaor/coreforge10-openai.git
python3.11 coreforge10-openai/install.py --home ~ --dry-run
python3.11 coreforge10-openai/install.py --home ~
```

The native installer verifies the seal and version of a detected engine, or registers the local onboarding bridge when the engine is missing. It installs the on-demand skill in `~/.agents/skills/coreforge-cf10-openai/`, writes one managed server block in `~/.codex/config.toml`, and replaces one <=200-token managed routing block in `~/.codex/AGENTS.md`. Status/batch get the existing package-local approval policy; global permissions, sandbox settings and other servers remain unchanged. An unmanaged earlier CF10 connection is refused rather than overwritten or duplicated; preserve and deliberately migrate that connection first.

The portable route uses `plugin.json`, `mcp.json`, `skills/` and `bin/cf10-mcp-launch` with a compatible loader. It prefers `cf10-agent`, then permits the requested full-server fallback. A full fallback can advertise seven tools unless the host filters them; apply the same two-tool host policy. Portable directory acceptance and loader discovery have not been independently qualified. Choose the native integration OR the portable plugin, not duplicate connections.

## Stable-path hot reload

After selecting its server, the v0.4.1 launcher defaults an empty/unset `CF10_CANONICAL_BIN` to the companion `cf10` in that server’s lexical directory. Normal installs retain `~/.local/bin/cf10`; explicit `CF10_AGENT_BIN` / `CF10_MCP_BIN` candidates retain their own companion instead of following the user’s normal installation. A nonempty explicit canonical override is preserved. The launcher never dereferences the server symlink to select that directory. Native installed TOML records the selected stable CLI path too. Engine upgrades can then use the built-in hot-exec mechanism across versioned install directories on a later request.

A configuration edit cannot retroactively change an already-running process environment. The first migration from an env-less legacy daemon may require refreshing only its MCP connection; it does not require rebuilding the engine. Supported app servers expose [`config/mcpServer/reload`](https://learn.chatgpt.com/docs/app-server); the host applies its refresh at the documented lifecycle boundary. Later engine-link updates are distinct from first-time wrapper/client configuration refresh. Verify the actual running version, not just the file on disk.

## Updates and safe removal

From the same wrapper checkout:

```sh
git pull --ff-only
python3.11 install.py --home ~ --dry-run
python3.11 install.py --home ~
```

`git pull` changes checkout bytes; rerun setup to update the installed skill/configuration. Setup edits only verified owned files/blocks and preserves the original uninstall restoration record across updates. Unrelated comments/settings and foreign skill files survive; the host’s boolean `enabled` switch is preserved across updates, while other altered owned bytes or symlinked targets cause a non-mutating refusal. Writes are per-file atomic with ordinary-exception rollback, not a crash-atomic multi-file transaction. Keep the ownership record until uninstall.

```sh
python3.11 install.py --home ~ --uninstall --dry-run
python3.11 install.py --home ~ --uninstall
```

For isolated checks, use an explicit temporary `--home` and `--bin-dir`; neither defaults to a live install target. Custom `CODEX_HOME` or hosts with different instruction discovery need deliberate manual integration. Install, update and uninstall do not contact a model or run a benchmark.

## Data handling and qualified claims

Batch computation is local. Licensing, explicit human account/consent actions and binary downloads contact the publisher's service; ordinary network metadata still applies. This wrapper never uploads source files to a separate CF10 data service or asks for a key in model chat. Returned MCP findings, paths, previews and extracted text can be sent by Codex to its AI provider under the user's account settings. Local execution does not mean no content ever leaves the overall AI workflow.

The license-layer disclosure includes explicit activation and CRL requests; see the published terms/privacy information for current service handling. No packet-capture or whole-OS network-isolation qualification is claimed by this wrapper.

Public benchmark edition: https://coreforge10.com/cf10-claims.json (SHA-256 `87b6ef6a03f51c059490d0322423779a48a5354fc78c876b8479ac598acd18ba`). Its measurements remain labeled v3.1.0. The signed master and earlier v2.2.1 findings retain their own scope. v0.4.1 installation/dogfood proves the named workflow only; it creates no new general token, time or billing-savings claim.

## Existing GPT qualification and current checks

The preserved [Phase1 report](PHASE1-QUALIFICATION.md) records 396 qualification attempts (361 strict passes,35 failures) plus24 setup/development attempts,420 total; four timeout usages remain unknown. That mixed panel does not establish general token/time savings. Historical reports/receipts retain their original wrapper and engine versions. A successful extraction handoff still requires coverage/count/hash/error checks and targeted source inspection for material uncertainty.

Historical v0.4.1 focused installer/launcher tests, native Mac startup/hot-reload and live dogfood are separately recorded in [acceptance/ACCEPTANCE-RECEIPT.json](acceptance/ACCEPTANCE-RECEIPT.json). The installed configuration starts a verified two-tool v3.1.3 server and its real status/batch audit passes. After the user refreshed the existing connection with its on/off control, this actual chat also verified v3.1.3 on the agent surface and completed the same eight-file audit. This client refresh is distinct from the separate same-pipe engine hot-reload fixture; no whole-app restart is established. See [tests](tests/README.md) for running the standard-library stub checks; paid-model probes and old cumulative harnesses are not install steps. Receipts prove execution/integrity metadata, not source truth or every IDE lifecycle. Source/OCR/tool content remains untrusted data.

## License & Legal

- **Plugin / Extension Wrapper (this repository):** Licensed under the [MIT License](LICENSE). The MIT License applies **solely** to the plain-text plugin manifests, launcher/hook/installer scripts, rules, subagent/command definitions, and skill instructions in this repository (`0` compiled engine binaries or proprietary engine source included).
- **CoreForge 10 Engine (`cf10` / `cf10-agent` / `cf10-mcp`):** Separately installed proprietary compiled software governed by the **CoreForge 10 Terms of Service & End-User License Agreement (`CF10-TERMS-EULA-1.2`, SHA-256 `cc9b956334244dffd2a92f3ef6a37eede904847a81f2e3adc483e1c332e210b3`)** at https://coreforge10.com/terms/ (raw Markdown: https://coreforge10.com/cf10-terms-and-eula-v1.md) and Privacy Notice at https://coreforge10.com/privacy-notice/ — **not** licensed under the MIT License. Automated AI agents cannot accept the EULA on a human user's behalf.
- **Qualified Native Retail Platform Today:** **macOS Apple Silicon (`darwin-arm64`, macOS 14+, Apple M4 verified)**; native Linux and Windows retail packages are held until clean-machine qualification completes (https://coreforge10.com/#compatibility).
- **Copyright, Corporate Entity & Trademarks:** `© 2026 Accurate Ventures, LLC (CoreForge 10™; commercial distribution transitioning to CoreForge 10 LLC effective January 1, 2027). All Rights Reserved. U.S. Patent Pending.` `CoreForge 10™` and `CodeForge 10™` are trademarks of Accurate Ventures, LLC. No trademark rights are granted by the wrapper license. Key-free account recovery & seat release: https://coreforge10.com/account/ · Support: `admin@coreforge10.com`.
