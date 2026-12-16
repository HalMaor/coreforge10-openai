# OpenAI Codex wrapper v0.3.0 cumulative qualification

2026-12-16. CF10 remains the fixed sealed v2.2.1 engine. Only the OpenAI wrapper changed. The manual Git package is prepared at the public-repo root layout; no commit, public repository publication, directory submission or live-user installation was performed.

## Outcome and scope

**518 native attempts across nine requested model IDs and 43 representative user goals: 478 strict PASS, 40 strict FAIL. All planned attempts are accounted for.** Failures include incorrect results, interface misuse and bounded timeouts. This is a software/workflow qualification, not a customer accuracy rate. Passing installer/transport tests does not turn those failed user tasks green.

The first cumulative sweep ran all 36 goals on all nine models, plus 27 ordinary-tool comparisons: 351 attempts, 335 PASS / 16 FAIL. New goals added syntax-only contact cleanup, a new ranking control, compound event audits, 5,000-row CSV upserts, raw document integrity/chunking, hidden CI files and 24 receipts. Those seven new goals ran with and without the plugin on all nine models: 126 attempts, 114 PASS / 12 FAIL. Post-hoc retuning used 21 selected attempts (14 PASS / 7 FAIL). A final compact-guide panel used 20 attempts (15 PASS / 5 FAIL), including a controlled Medium/High comparison.

The original v0.2.0 70-session qualification remains separate in WORKFLOW-REPORT.md. It is not included in these 518 attempts.

| Requested model | First sweep, plugin | New goals, plugin | New goals, ordinary tools |
|---|---:|---:|---:|
| gpt-6.3-astra | 36/36 | 7/7 | 6/7 |
| gpt-6.2-astra | 36/36 | 7/7 | 7/7 |
| gpt-6.2-sol | 34/36 | 7/7 | 7/7 |
| gpt-6.1-terra | 35/36 | 7/7 | 6/7 |
| gpt-6.1-sol | 36/36 | 7/7 | 7/7 |
| gpt-6-astra | 36/36 | 7/7 | 7/7 |
| gpt-6-sol | 34/36 | 6/7 | 6/7 |
| gpt-6-luna | 29/36 | 4/7 | 4/7 |
| gpt-5.6-luna | 33/36 | 5/7 | 7/7 |

These columns compare the first expanded-guide snapshot with the seven new goals under the 200-token rule. They are different cohorts, not repeat trials or a before/after model ranking. Raw requested model IDs are recorded; backend aliases/weight identity were not independently established. Four hidden/reserved catalog entries were excluded. The native client was codex-cli 0.178.0-alpha.5 on macOS Apple Silicon. All nine used Medium; only the two Luna IDs also received the limited High panel below. Web/mobile/IDE lifecycles, audio, other clients and every possible reasoning mode were not qualified.

## Tuning and observed model differences

The standing rule is **200 o200k / 199 cl100k tokens including markers**. It keeps file arithmetic/counts in native code, charts in GPT vision and requires the recipe before offload. The on-demand guide was reduced from 2,586 to 1,961 o200k tokens before its optional model-reference link. This is measured instruction-text reduction, not a promised whole-task saving.

The compact guide puts contact policy and compute-then-copy first, preserves all post-call guards, and gives exact additional recipes. An optional installed model-guidance reference records the observed tradeoffs without automatic model guessing or changing a user's selected model/reasoning setting.

| Requested model | Medium, compact guide | High, same compact guide |
|---|---:|---:|
| gpt-6-luna | 0/4 | 4/4 |
| gpt-5.6-luna | 4/4 | 3/4 |

Four goals per row: old CSV ranking and four-receipt reconciliation, plus the new ranking and explicit syntax-preserving contact control. Same compact guide, one observation per goal/effort. GPT-6-Luna recovered all four at High; GPT-5.6-Luna did better at Medium on this panel. High is not a universal better setting. These are development-exposed diagnostics, with time/cache/order effects, not held-out population estimates. Both unchanged-model checks (Astra6.3/Sol6.1, contacts and receipts) passed all four attempts.

For 24 rendered receipts, six model pairs produced fully correct output in both arms. The observed plugin-minus-ordinary changes were:

| Requested model | Ordinary / plugin seconds | Total input | Uncached input | Output |
|---|---:|---:|---:|---:|
| gpt-6.3-astra | 47.24 / 49.66 | -41.1% | -39.0% | +16.1% |
| gpt-6.2-astra | 73.79 / 46.21 | -58.9% | -56.2% | -4.7% |
| gpt-6.2-sol | 87.98 / 55.62 | -49.5% | -3.2% | -5.5% |
| gpt-6.1-terra | ordinary arm timed out; plugin passed | n/a | n/a | n/a |
| gpt-6.1-sol | 46.87 / 51.24 | -18.5% | +12.7% | +14.8% |
| gpt-6-astra | 46.41 / 46.95 | +10.5% | +6.2% | +4.9% |
| gpt-6-sol | ordinary arm timed out; plugin passed | n/a | n/a | n/a |
| gpt-6-luna | both failed | n/a | n/a | n/a |
| gpt-5.6-luna | 50.48 / 69.75 | -1.0% | -13.7% | +40.4% |

Only two of the six equal-success pairs were faster with the plugin (GPT-6.2-Astra and GPT-6.2-Sol). Total input fell in five, uncached input in four and output in two. GPT-6.1-Sol was 9.32% slower despite lower total input, with higher uncached input/output. Two ordinary-arm timeouts are not measured speed wins. GPT-6-Luna failed both 24-receipt arms at Medium. All these are single paired observations under shared-host/provider load; no crossover threshold or universal model preference is established.

Native input includes cached input as a subset. Reasoning tokens are a subset of output and are never added twice. Seven attempts have no reported usage; their unknown cost is not zero. Wall time is the native child job duration, excluding fixture staging, independent scoring and later Ragnar transfers. No invoice, weekly-quota saving, image-only billing audit, provider-priced dollar total or customer-average saving is asserted. Correct plugin results without a completed CF10 batch are not counted as engine execution.

## What the new recipes actually establish

- Compound structured-event checks work for required/nonempty fields, strict-greater numeric thresholds and regexes. partner_compute processes records, not file contents; it is not full JSON Schema. Native code remains appropriate for whitespace/type/extra-key policy and uncapped occurrence counts. Most new user tasks used efficient native code, so no automatic offload rule was added for these jobs.
- All 18 user-workflow 5,000-row CSV-to-SQLite upsert attempts passed every value. The independent engine contract also passed 1,200 generic rows/UPSERT statements and 125,001-row readback under a compatible reader. normalize_contacts=false, safe identifiers and known schema matter; this does not certify every arbitrary header/type mapping or remote D1 writes.
- Non-contact MD/TXT extraction retains records with unique_all and optional chunk metadata. These are 120-character previews, at most 64 chunks, not full RAG text. doc_sha256 is normalized text, not raw-file provenance.
- include_hidden=true found both synthetic hidden leaks that defaults missed. This is a regex/path regression check, not a security certification. Correct subdirectory root/suffix selection recovered both files versus one under the misleading glob.
- The admission boundary processed 5,000 of 5,001 items and explicitly disclosed the omission. pack_chunk_rows=100 admitted all 125,001 test rows; default25 admitted125,000. Limits depend on the lease; advertised maximum-cap arithmetic is not a RAM/performance guarantee. Empty PDF-only input produced a misleading admission/license-range error; native PDF processing itself was not tested by that diagnostic.
- Preserve executed=true errors and existing sinks, inspect cap/truncation metadata and use native fallbacks for unsupported formats. No unchanged retry/relicense loop is recommended.

The first engine-contract run retained two read-only SQLite failures. Canonical URI/connection closure did not fix them. A six-row diagnostic isolated an observed reader-compatibility limit: Apple SQLite3.51 read-only opens failed before/after closing the own MCP, while an authorized ordinary connection initialized sidecars; existing Python3.13/SQLite3.54.1 passed both full-value checks. Earlier failures remain retained. No engine repair or waiver occurred.

## Failure interpretation and remaining limits

Original U13 said invalid email must be null without defining syntax/deliverability policy; the strict oracle expected example.com addresses retained. This is a policy mismatch under ambiguous wording, not proof of explicit-policy defiance. U19 asked exact email extraction and is a clearer mismatch. Neither failure was rescored away. Fresh M02 supplied an explicit regex/phone policy and required reserved/noreply/example values retained; some Luna attempts still failed.

Other observed failures included incorrect rankings/sums, invalid JSONL, unsupported anchors_path, passing a PNG/directory as JSON input_path, wrong adapter/regex and final-answer copying errors even when a native script printed the correct list/hash. Successful OCR fields alone did not establish a correct reconciliation. Final hashes/counts verify artifact integrity, not source policy or semantic truth. Retain full deterministic artifacts and verify material results; a model's last sentence is not equivalent to its tool output.

The 36-goal first sweep used a 194-token rule and expanded guide. Later cohorts used the 200-token rule; the last20 used the compact guide. All frozen source hashes, per-attempt failures, prompt hashes, exact planned jobs and complete-sink readbacks are retained. The final optional model-reference documentation was linked after inference; installation/link integrity is checked separately. New controls became development-exposed once inspected. No four-model consensus, general all-GPT guarantee or new website claim is signed by this report.

## Packaging, legal and evidence

The updater now applies new owned rules/skills after git pull instead of returning already_installed. It preserves original restoration data, refuses modified/unowned conflicts, retains explicit full-tool policy and excludes generated bytecode. Per-file atomic replacement and exception rollback are not a crash-atomic transaction or a guarantee against simultaneous external editors.

Installer checks passed17/17 on Ragnar and17/17 on Hecate; fresh native Mac transport/persistence checks passed7/7 with the200-token rule. Harness orchestration8/8 and contract reference helpers3/3 passed; earlier unchanged JSONL verifier8/8 evidence remains separately dated. Native fresh-prompt checks cover sandbox project discovery, not observed real compaction or default-home/desktop UI lifecycle. The engine installer and metadata fetched successfully through curl; no clean-machine binary installation was performed.

LICENSE is COUNSEL's exact1,100-byte MIT body (SPDX prefix removed), manifest license=MIT, author email admin@coreforge10.com. The legal footer reserves the separate engine's proprietary/patent notice and trademarks. The source has no engine binaries/source. README distinguishes CF10 Hub licensing traffic from MCP results that may reach the AI provider; periodic CRL consumer behavior is not asserted from a dormant source module.

- acceptance/CROSS-MODEL-MEASUREMENTS.json contains all518 accounted attempts and90 matched ordinary/plugin pairs.
- acceptance/MEDIUM-MEASUREMENTS.json preserves the498-attempt intermediate result.
- acceptance/INDEPENDENT-CUMULATIVE-REVIEW.md provides independent source/semantic/accounting review.
- acceptance/ACCEPTANCE-RECEIPT.json and FILE-MANIFEST.json identify the final software evidence and exact bundle.
- Full raw events, fixture manifests, SQL readbacks and original failures stay on Ragnar outside the public wrapper. Reproduction helpers are maintainer tools, not installation steps.

Engine binary SHA256 remains73c8266f326034a9946fb94c5a4ec8b9e4e17edb275418b4a6cf17053600f110. cf10-claims.v2.json remains6aac60fd6431df5105a237fe07ed6fd7e6b4af640fa646743452458e60d9cac2. No engine/shared routing/claims edits, production-host jobs, external DB writes or publication occurred.
