# Local adapter recipes (CF10 >=2.2.1)

The [seven captured MCP schemas](mcp-tools.v221.json) are an on-demand v2.2.1 reference. The host supplies the authoritative MCP `tools/list` schemas. The package does not fork those schemas or serve a second MCP process. Seven tool names are stable; `cf10_multicore_batch` selects one of eight adapters.

| Tool | Use |
|---|---|
| `cf10_multicore_status` | Version, seal, license/trial, workers, hardware availability. |
| `cf10_multicore_batch` | Execute an eligible local batch using a recipe below. |
| `cf10_db_write_benchmark` | Explicitly requested local SQLite throughput and full-table parity tests. |
| `cf10_gpu_benchmark` | Explicitly requested hardware numeric benchmark; retain fallback/backend labels. |
| `cf10_pool_contention_benchmark` | Explicitly requested publishing-lane contention test. |
| `cf10_grade_run` | Record a requested benchmark review; not mandatory per ordinary call. |
| `cf10_benchmark_report` | Read existing benchmark receipts. |

## Batch envelope

```json
{"adapter":"document_chunk_extract","shared_config":{"input_path":"/absolute/pages.json","max_summary_tokens":650},"output_sink_path":"/absolute/leads.jsonl"}
```

`pool` optionally selects `data`, `publishing`, or `gpu`. `return_all_items` defaults false; keep complete output in the sink. `force_batch` is an explicit exception, not a default. `sqlite_sink_path` requests a local SQLite sink; confirm authorization and path first. Do not point a test at a live database. Summary-budget failure `summary_token_budget_unreachable` is a failure, not a truncated success.

| Adapter | Useful `shared_config` fields / inputs |
|---|---|
| `codebase_file_scan` | `root_dir`, `glob`, `regex_rules` (map of names to regex), `max_summary_tokens`; inspect `compact_findings`, `truncated_files`, and uncapped `per_rule_match_totals`. Read only relevant flagged windows next. |
| `gpu_semantic_index` | `root_dir`, `glob`, `query`, `top_k`; shared-keyword BM25 discovery, cached vector scoring. Check returned paths and lines; known names go to `rg -n`. |
| `document_chunk_extract` | `input_path` containing records with `doc_id`, `html` or `text`; use `output_sink_path` for all extracted leads. Compare IDs and fields with the required task output, not preview length. |
| `property_contact_etl` | `input_path` with contact/property records; request a complete sink; use sink_scope: logical_all to retain uncontactable/duplicate records, unique_all for deliberate deduplication, or default unique_actionable only for lead lists. Verify missing-contact states. |
| `d1_sql_pack` | `input_path`, `table`, `columns`; inspect statement-size and full-value parity. SQL preparation is not remote D1 execution. |
| `partner_compute` | Deterministic JSON record audit only: required_fields, regex_rules and numeric_thresholds (strict greater-than). It does not execute arbitrary Python, general arithmetic or language-model reasoning. Numeric-type validation is separate; preserve original-record identity when reporting failures. |
| `gpu_spatial_matrix` | Records: id, lat, lon. Config: anchors (id/lat/lon/value), radius_miles; optional min_corroborating_hits/min_anchor_value. Validate present finite coordinate values first; the engine may default an omitted coordinate to zero. Zero itself is valid. Use provided coordinates, not invented geocoding. Confirm spherical miles and admitted pair cap. Numeric tolerance and full-job wall time differ from shader timing. |
| `gpu_vision_ocr` | `root_dir`, `include_exts:[".png"]`, or `input_path` with `image_path`; use >=4 images and optionally `pool:"gpu"`. Verify extracted fields against images/known truth; retain `adapter_status`, `ocr_error`, backend and per-image failures. |

## CLI fallback

The external CLI supports the same adapters without a Python/Node MCP proxy:

```sh
~/.local/bin/cf10 run-batch --adapter document_chunk_extract \
  --shared-config '{"input_path":"/absolute/pages.json","max_summary_tokens":650}' \
  --output-sink /absolute/leads.jsonl --enforce-routing-skip --agent-client gpt-codex
```

Unlike MCP, CLI routing enforcement is opt-in: include `--enforce-routing-skip`. A skipped task still needs the ordinary direct fallback. Do not run grading or benchmark suites merely to initialize a normal task.
