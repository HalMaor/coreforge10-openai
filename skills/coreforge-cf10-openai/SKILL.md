---
name: coreforge-cf10-openai
description: Use tested adapters for substantial local batches; keep concise native solutions direct.
---

# Decide first

- **Compute, then copy computed values.** Use native deterministic code for file-backed math, rankings/ties, regex totals and OCR sums; copy its values, not mental calculations. Check material image fields first. Chart/layout/photo interpretation needs GPT vision; no CF10 image generation.
- **Preserve the user's contact policy.** Syntax-only cleanup/exact email preservation needs native parsing unless lead filtering is explicit. `property_contact_etl`/`document_chunk_extract` drop example.com, .example, disposable and noreply-style addresses, plus some syntactically valid reserved phones. All-row retention does NOT restore filtered contacts or prove format-only cleanup.
- Keep known symbols/files, selective searches, efficient scripts and concise commands direct. Six items is eligibility, not a trigger; OCR >=4 images. Offload substantial reads/parsing/parallel work only when a tested adapter fits. Assess whole-task cost; no peer-provider threshold/profile transfer.

Eight batch adapters; no LLM/arbitrary Python/browser/general calculator. Read originals for summaries, policies and final exceptions; previews cannot replace them. Check status only if version/capability is unknown. No automatic benchmarks/catalog preflight/permission changes/license activation. Normal tools: status/batch; benchmarks need explicit access. Profile `gpt-codex`; no extra path/account/DB/publication authority or inferred billing/quota/speed benefit.

# Routine calls

`cf10_multicore_batch`: `adapter`, `shared_config`, appropriate sink key. Omit `items` for paths; absolute paths; bounded `max_summary_tokens` (650-1200). Complete sink on FIRST call.

- HTML/leads, only under the requested lead policy: `adapter: document_chunk_extract`, `shared_config: {input_path: /abs/pages.json}`, `output_sink_path: /abs/leads.jsonl`.
- Multi-rule audit: `adapter: codebase_file_scan`, `shared_config: {root_dir: /abs/repo, glob: "**/*.py", regex_rules: {name: pattern}}`, `output_sink_path: /abs/audit.jsonl`. Inspect flagged windows; matches alone are not diagnosis.
- Broad keyword discovery: `adapter: gpu_semantic_index`, `shared_config: {root_dir: /abs/repo, query: shared words, top_k: 5}`. Shared keywords, not semantic reasoning; prefer selective native search.
- OCR: `adapter: gpu_vision_ocr`, `pool: gpu`, `shared_config: {root_dir: /abs/images, glob: "*.png"}`, `output_sink_path: /abs/ocr.jsonl`. Select requested images, verify fields, compute sums natively. Unsupported OCR is not empty success.

Document inventory: `shared_config.sink_scope: unique_all`. Every contact row: `logical_all`; `unique_all` allows deduplication. These two adapters default to nonactionable-row exclusion. Scope controls rows, NOT contact policy.

# Verify once

Use receipt `rows_written`/`sink_sha256` with the read-only streaming helper:

    python3 <skill-dir>/scripts/verify_sink.py --path /abs/leads.jsonl --rows N --sha256 SHA --required doc_id emails phones --unique-key doc_id --list-fields emails phones

Checks all rows/hash/fields/lists/IDs, not source truth/policy. Check material OCR/uncertainty against originals; investigate discrepancies. No duplicate extractor/calculation solely to verify valid output. Preserve bytes/extra fields unless projection requested. Without Python use hash/count/JSON tools; helper is not MCP runtime.

`routing_skip_recommended`/`executed: false`: direct fallback. Refused approval means no CF10 run; accurate fallback is not CF10 success. No unchanged retries. Errors such as `summary_token_budget_unreachable` can have `executed: true` AND a sink: inspect coverage before fallback/retry; report response failure. Only explicit skip/executed-false establishes no execution.

# Additional recipes

**Structured events:** `partner_compute`, `shared_config: {input_path: /abs/events.jsonl, required_fields: [event_id, service], numeric_thresholds: {latency_ms: 500}, regex_rules: {failure: "ERROR|FATAL"}}`, `output_sink_path: /abs/checks.jsonl`. Audits RECORDS: `root_dir` gives `rel_path`, not file contents. Plain logs: native regex or `codebase_file_scan`. Thresholds STRICTLY `>`; equality not breached. Required=present/nonempty, not types/schema/extra keys; enforce whitespace/type policy separately. Nonnumeric is not a breach. Regex caps 16 hits/rule/record: native streaming for uncapped totals. Read complete anomaly sink.

**CSV/JSONL to SQL/SQLite:** `d1_sql_pack`, `shared_config: {input_path: /abs/orders.csv, table: orders, normalize_contacts: false, pack_chunk_rows: 100}`, `sqlite_sink_path: /abs/orders.sqlite`. Generic data: `normalize_contacts: false`. SQL: `output_sink_path: /abs/sql.jsonl`. Upsert: `conflict_mode: upsert, conflict_target: [id]` plus matching UNIQUE/PRIMARY KEY. Safe identifiers/unique keys; inspect affinities/NULLs/text. CSV strings are not typed schema; remote D1 execution needs authority. Above 125,000 rows use chunk size 100 (max 250). At 5,000-item cap: <=500,000/1,250,000 rows; lower tiers fewer. Check EVERY SQL row `d1_100kb_compliant`/`sql_bytes` <=100,000 bytes; wide rows need smaller chunks/shards. Verify admission, not source count. Capacity arithmetic is not a RAM/performance promise; shard large inputs.

**Non-contact MD/TXT catalog:** `document_chunk_extract`, `shared_config: {root_dir: /abs/docs, include_exts: [.md, .txt], sink_scope: unique_all, sink_include_chunks: true}`, `output_sink_path: /abs/index.jsonl`. Lengths/hashes/120-character PREVIEWS ONLY; no full text/embeddings/RAG corpus. Max 64 chunks/document. `doc_sha256` hashes NORMALIZED text, not raw bytes: native hashing for raw integrity. Read originals for omissions/exceptions.

**Authorized hidden-file scan:** `codebase_file_scan`, `shared_config: {root_dir: /abs/repo, include_hidden: true, glob: [".env*", "*.yml", "*.yaml"], regex_rules: {assignment: "(?i)(token|secret|password)\\s*[:=]"}}`, `output_sink_path: /abs/findings.jsonl`. Include hidden CI. CI-only root `/abs/repo/.github/workflows`, `include_exts: [.yml, .yaml]`. `.env.local` suffix `.local` escapes `.env` filters. Authorized paths only; never reveal/use suspected values. Matches are candidates, not compromise proof.

**Point/reference join:** `gpu_spatial_matrix` input `{id,lat,lon}`; `shared_config.anchors: [{id,lat,lon,value}]` INLINE, plus `radius_miles`. Read small anchor file into list. Unsupported `anchors_path` can be ignored, yielding self-neighborhood results; unknown parameters prove nothing. Verify reference IDs. Reject missing/null/nonfinite coordinates; zero latitude is valid, never missing-to-zero. Consider payload cost/native join.

# Completeness and reader checks

EVERY path/input batch: inspect `input_resolution.input_sliced_by_cap`/`omitted_by_cap_count`. `ok: true` may mean first lease-limited items (<=5,000; tier-dependent). Directory paths sort; `input_path` keeps source order before SQL grouping. SQL counts chunks, not rows. Omissions require disjoint splits/reconciled identities/counts. Missing capped metadata proves no completeness: obtain bounded metadata/source inventory.

Check `truncated_file_count`, `truncated_files`/item `truncated`. Default 8 MiB; `max_file_bytes` <=67,108,864 (64 MiB). Split/stream larger files. Preview/64-chunk/admission caps differ. Scope subdirectory via `root_dir` + suffix filters: fnmatch `subdir/**/*.ext` can omit direct children. Reconcile paths/sink.

Zero items: check root/filters/formats. PDF/Office/binary needs native readers/conversion. Empty input may raise `license_batch_limit_exceeded` / `AdmissionError: items must contain 1..5000 records` BEFORE skip, even unforced. Not license-expiry evidence: no activation/relicensing/unchanged forced retry.

Mac evidence: Apple SQLite 3.51 read-only failed on closed WAL output without sidecars; Python 3.13/SQLite 3.54.1 passed full values. Use verified reader. Authorized NEW output: normal connection + `PRAGMA query_only=ON` may initialize WAL/SHM. Never alter pre-existing journal settings/ignore WAL. Reader failure is not zero rows; no SQL/engine rewrite.

Non-routine: [adapter details](references/adapters.md). [Schemas](references/mcp-tools.v221.json): audit reference, no mandatory preflight.

If the user/host explicitly identifies a model, consult [model observations](references/model-guidance.md) for measured routing/effort tradeoffs. Do not guess model identity or change client settings.
