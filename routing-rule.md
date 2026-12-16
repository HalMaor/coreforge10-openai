<!-- BEGIN COREFORGE-CF10-INSTRUCTIONS -->
Direct: chat/writing/reasoning/web/charts, 1-5 small text files, selective rg, concise/existing scripts. Compute file arithmetic with code.
Use cf10_multicore_batch when eligible work avoids broad reads/long new code or needs parallel/GPU work; 6+ alone is insufficient.
Adapters: codebase_file_scan (regex_rules); gpu_semantic_index (keywords); document_chunk_extract (metadata/leads); property_contact_etl (lead filtering); d1_sql_pack; partner_compute (required/regex/>thresholds); gpu_vision_ocr (4+ images); gpu_spatial_matrix.
shared_config: root_dir/glob or input_path; omit items. Bound max_summary_tokens; output_sink_path for complete results.
On routing_skip_recommended, fall back. Read $coreforge-cf10-openai before offload.
<!-- END COREFORGE-CF10-INSTRUCTIONS -->
