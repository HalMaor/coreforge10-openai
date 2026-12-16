---
name: coreforge-cf10-openai
description: Offload large or compound local batches when CoreForge 10 replaces broad reads, lengthy custom code or parallel/GPU-heavy processing. Keep concise direct solutions outside this skill.
---

# CoreForge 10 for Codex

Keep known-symbol search, small known-file work, concise direct commands and existing efficient scripts direct. Six items is an eligibility floor, not a reason to offload. Simple totals, one-condition record filters and selective keyword searches often need one ordinary command; do not add CF10 or a status call to them. Choose CF10 when its tested adapter replaces broad reads, repeated/complex parsing, lengthy new code, or genuinely substantial parallel/GPU work.

For file-backed arithmetic, rankings, regex occurrence totals and OCR-derived sums, compute with a concise deterministic script instead of mental arithmetic. CF10 is not needed for those small calculations.

Before contact extraction/ETL, distinguish **syntax-preserving cleanup** from **lead filtering**. Both property_contact_etl and document_chunk_extract intentionally suppress example.com, .example, disposable and noreply-style addresses; the phone filter can also reject syntactically valid reserved numbers. If the user wants every syntactically valid contact retained or supplied a different validation policy, use a concise direct parser for that task. A correct sink hash does not prove the requested contact policy was preserved. Do not silently present lead-filtered output as a format-only cleanup.

Use the current tool schema and these recipes directly. Do not load the full schema/reference catalog or inspect raw HTML just to start a standard path-based batch. Check status only when version/capability is unknown; a previously verified engine needs no repeated status call.

CF10 is not a language model, arbitrary Python executor, web browser, or general spreadsheet calculator. Document extraction returns metadata/contact fields and chunk previews: read original evidence for summaries, exceptions or policy meaning. Chart/photo interpretation remains with GPT vision.

## Routine calls

Call `cf10_multicore_batch` with paths and omit inline `items`:

- HTML/leads: `adapter: document_chunk_extract`, `shared_config: {input_path: /absolute/pages.json, max_summary_tokens: 650}`, `output_sink_path: /absolute/leads.jsonl`.
- Multi-rule audit: `adapter: codebase_file_scan`, `shared_config: {root_dir: /absolute/repo, glob: **/*.py, regex_rules: {rule_name: pattern}, max_summary_tokens: 900}`. Keep uncapped totals; read only flagged implementation windows.
- Keyword discovery: `adapter: gpu_semantic_index`, `shared_config: {root_dir: /absolute/repo, query: shared words, top_k: 5, max_summary_tokens: 900}`. This uses shared keywords, not arbitrary semantic reasoning.
- OCR: `adapter: gpu_vision_ocr`, `pool: gpu`, `shared_config: {root_dir: /absolute/images, glob: *.png, max_summary_tokens: 1200}`. Use >=4 images. Select only requested files and verify required fields.

For a full document metadata catalog use sink_scope: unique_all; the default contact-only sink can omit documents with no contacts. When every source record must survive contact cleanup, set shared_config.sink_scope to logical_all (or unique_all only when deduplication is intended). The default lead-only sink can drop records with no valid contact. Never silently convert missing coordinates or observations to zero. Validate required latitude/longitude before geo offload.

For complete extraction, request the final sink on the first call. Use the bundled read-only verifier once with rows_written and sink_sha256 from the engine receipt:

    python3 <skill-dir>/scripts/verify_sink.py --path /absolute/leads.jsonl --rows N --sha256 SHA --required doc_id emails phones --unique-key doc_id --list-fields emails phones

It streams all rows, checks the receipt hash, required fields and duplicate IDs, and prints compact results. It does not prove the semantic truth of source content: check a small source sample if needed and investigate discrepancies. Do not rebuild a second extractor or repeat the full deterministic math/regex calculation solely to verify a successful sink. Receipt/shape checks establish output integrity; independent semantic/reference testing belongs in qualification or discrepancy investigation. OCR and uncertain source meaning still require checking material fields against source evidence. Extra output fields do not require rewriting it; preserve valid sink bytes unless a different projection was requested. If Python is unavailable, ordinary hash/count/JSON tools remain usable; the helper is not an MCP runtime.


A `routing_skip_recommended` response did no work: execute the direct fallback. Unsupported OCR is not an empty success. On refused approval, report that CF10 did not run; do not count a later direct fallback as CF10 success. Do not retry an unchanged failing call.

Read [adapter details](references/adapters.md) only for non-routine parameters, SQL, contacts, geo joins or requested benchmarks. [Captured seven-tool schemas](references/mcp-tools.v221.json) are compatibility/audit reference, not a required preflight. Normal Codex configuration exposes status and batch; benchmark tools remain available through the external CLI or an explicit full-tool installation.

## Additional bounded batch recipes

These are available recipes, not instructions to replace a concise command. Evaluate correctness and the whole task cost for the chosen GPT model. No separate model profile or crossover number is justified by peer-provider results alone.

- **Structured logs/SLA checks**: `partner_compute`, `shared_config: {input_path: /abs/events.ndjson, required_fields: [event_id, service], numeric_thresholds: {latency_ms: 500}, regex_rules: {failure: "ERROR|FATAL"}, max_summary_tokens: 700}`, `output_sink_path: /abs/audit.jsonl`. Useful for compound 1,000+ event checks. Thresholds are strictly `>`; equality is not a breach. Required means present/nonempty, not type validation or extra-key drift detection. Nonnumeric values are not threshold failures: validate types separately when required. Read the complete sink for every anomaly, not just the compact preview. Regex lists retain at most 16 hits per rule per record, so they cannot certify uncapped occurrence counts; count occurrences with native streaming code when that is the goal. Whitespace-only/type-invalid fields need the user's explicit validation rule; presence/nonempty alone is not a full schema contract.
- **Non-contact CSV/JSONL to SQLite or SQL**: `d1_sql_pack`, `shared_config: {input_path: /abs/orders.csv, table: orders, normalize_contacts: false, pack_chunk_rows: 100, max_summary_tokens: 700}`, `sqlite_sink_path: /abs/orders.sqlite`. For SQL instead, use `output_sink_path: /abs/orders-sql.jsonl` and `conflict_mode: upsert, conflict_target: [id]`; the destination needs a matching UNIQUE/PRIMARY KEY. Prepare locally; running SQL against remote D1 needs separate user authority. Explicitly choose safe unique key/column names and inspect resulting affinities/NULLs. CSV strings are not automatically a typed business schema. Above 125,000 source rows, set pack_chunk_rows to 100 (up to 250), then verify all rows were admitted. At a 5,000-item lease cap, 100 permits at most 500,000 rows and 250 permits 1,250,000. Lower-tier leases can admit fewer chunks; source row count alone never proves admission. Check every SQL row's d1_100kb_compliant/sql_bytes; wide rows can exceed 100,000 bytes even at those chunk sizes. Reduce chunk rows or shard in that case.
- **Non-contact Markdown/TXT inventory**: `document_chunk_extract`, `shared_config: {root_dir: /abs/docs, include_exts: [.md, .txt], sink_scope: unique_all, sink_include_chunks: true, max_summary_tokens: 650}`, `output_sink_path: /abs/doc-index.jsonl`. This preserves documents with no contacts and chunk hashes/lengths/120-character previews. It does not write full chunk text, embeddings or a complete RAG corpus. Open original sources for omitted text, final exceptions and answers. Chunk lists stop at 64 per document; measure completeness before building any downstream index.
- **Authorized hidden-file checks**: `codebase_file_scan`, `shared_config: {root_dir: /abs/repo, include_hidden: true, glob: [".env*", "*.yml", "*.yaml"], regex_rules: {credential_assignment: "(?i)(token|secret|password)\\s*[:=]"}, max_summary_tokens: 700}`. Include hidden folders to inspect CI workflows. Scope only user-authorized paths, keep suspected secret values out of responses and never activate/use them. For a CI-only pass, use root_dir `/abs/repo/.github/workflows` with include_exts `[.yml, .yaml]`; `.env.local` has suffix `.local`, so an `.env` extension filter alone will miss it. Pattern matches are review candidates, not verified compromised credentials.

For a point-to-branch geo join, use the documented `anchors` list in shared_config. `anchors_path` is not supported in this sealed version; an ignored filename can produce self-neighborhood results instead. Read the provided anchor file and pass the small list, or keep a concise join script native. Verify anchor IDs belong to the requested reference set before accepting a result. Large inline anchor payloads count toward the whole-task cost.

## Required post-call completeness checks

Inspect `input_resolution.input_sliced_by_cap` and `input_resolution.omitted_by_cap_count` after every path/input batch. `ok: true` can still mean only the first lease-limited items ran (up to 5,000, fewer on some tiers). Directory paths are sorted; input_path records retain source order before SQL grouping. If the omitted count is positive, report partial coverage, split disjoint source directories/input slices and reconcile counts/identities before claiming completion. SQL packing counts chunks, not source rows. A missing completeness field under a tight response cap is not proof of complete processing; request bounded metadata or verify against the source inventory.

Also inspect per-file truncation (`truncated_file_count`, `truncated_files` or per-item `truncated`). The default file read limit is 8 MiB; max_file_bytes can be raised only to 67,108,864 (64 MiB). Split larger inputs or use native streaming tools. Compact preview limits and per-item 64-chunk limits are distinct from input admission.

When 0 items resolve, first check the root, filters and supported formats. PDF/Office/binary-only folders need native readers or a deliberate conversion workflow. An empty folder can return `license_batch_limit_exceeded` / `AdmissionError: items must contain 1..5000 records` before routing-skip evaluation, even without force. That message on 0 resolved items is not evidence that a valid license expired. Do not activate/relicense or retry an unchanged forced call to fix empty input.

A failed response can have `executed: true` and an already-written sink (for example summary_token_budget_unreachable). Inspect the requested output and its coverage before any fallback/retry, and report the failed compact response honestly. Only an explicit routing skip with executed false promises that no batch ran.

On the tested Mac, Apple SQLite3.51 read-only opens failed on a closed WAL output with no sidecars, while the existing Python3.13/SQLite3.54.1 reader passed full value parity. This is a reader compatibility limit, not evidence that the DB has no rows. Use a verified compatible reader, or inspect an authorized newly created local output with a normal connection and PRAGMA query_only=ON; that may initialize WAL/SHM sidecars. Do not change a pre-existing database's journal settings or ignore WAL files. No SQL rewrite/engine change is needed for the compatible-reader path.

Scope a subdirectory by setting root_dir to that directory and include_exts to the intended suffixes. Avoid glob `subdir/**/*.ext`, which can omit direct children under the engine's fnmatch rules. Reconcile the source inventory, selected paths and complete sink before reporting success.

Profile is `gpt-codex`; no model guessing or unmeasured threshold overrides. Tool availability does not expand user permission to write databases, publish or access unrelated paths. Smaller context does not guarantee lower bills or more weekly quota.
