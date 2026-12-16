# CoreForge 10 OpenAI plugin — broad workflow qualification

**Built package: v0.2.0. Fixed engine: sealed CF10 v2.2.1. The campaign exercised 36 new user goals plus a separate 24-receipt workload in 70 actual native GPT sessions.**

The wrapper now works through Codex permissions, keeps ordinary work direct, and uses local offload selectively. It improved several workflows compared with its first implementation. These tests do not establish general customer billing or latency savings: efficient ordinary tools remained faster on several small structured jobs.

## What changed

- Configured the two routine MCP tools, status and batch, with explicit package-local approval. This fixes the real Codex exec cancellation: interactive approval is unavailable in exec mode. The first apparently successful extraction had actually fallen back to newly written code after that cancellation.
- Exposed two routine tools instead of all seven by default. Full benchmark/grading discovery is available with --include-benchmarks or the external CLI. Shared engine and tool implementation remain unchanged.
- Reduced unnecessary discovery and checking: routine recipes are available directly; a small read-only helper verifies complete JSONL receipt hash, row count, required fields, list fields and duplicate IDs. It does not establish semantic truth. Source meaning and OCR fields still need appropriate checks.
- Tuned the persistent rule to 194 o200k tokens including managed markers. Six items is an eligibility floor, not a command to offload. Chat, writing, reasoning, web responses, selective search and concise/existing scripts stay direct. No additional discovery call runs on every task.
- Kept invalid/missing information explicit. All-record contact cleanup uses logical_all, document catalogs use the requested scope, and missing coordinates never become invented zero coordinates.
- Distinguished true engine execution, skip, approval refusal, direct fallback and final task success. A correct fallback is not a CF10 execution win.

No live client configuration, shared engine/routing/claims file, production host, database or public site was changed. Installation was tested only in temporary homes. The local per-tool approval is not a filesystem path sandbox and is disclosed in the installer output and README.

## Coverage and observed routes

Every row below is a new user-goal fixture, not a renamed engine benchmark. All 36 goals have successful observations across the initial and selected follow-up campaigns. That is not a fresh full 36-case sweep of the final rule.

| Case | User interaction | Latest observed Sol route | Result/evidence |
|---|---|---|---|
| U01 | email drafting | Ordinary GPT/tools | PASS |
| U02 | transcript conditioned revision | Ordinary GPT/tools | PASS |
| U03 | translation | Ordinary GPT/tools | PASS |
| U04 | creative instruction following | Ordinary GPT/tools | PASS |
| U05 | tutoring | Ordinary GPT/tools | PASS |
| U06 | math reasoning | Ordinary GPT/tools | PASS |
| U07 | time conversion | Ordinary GPT/tools | PASS |
| U08 | constraint planning | Ordinary GPT/tools | PASS |
| U09 | csv budget | Ordinary GPT/tools | PASS |
| U10 | csv ranking | Ordinary GPT/tools | PASS |
| U11 | inventory arithmetic | Ordinary GPT/tools | PASS |
| U12 | same inventory quality audit | Ordinary GPT/tools | PASS |
| U13 | crm normalization unknown contacts | CF10 batch | PASS |
| U14 | local sqlite import | Ordinary GPT/tools | PASS |
| U15 | full document conflict final exception | Ordinary GPT/tools | PASS |
| U16 | meeting note synthesis | Ordinary GPT/tools | PASS |
| U17 | faq targeted retrieval | Ordinary GPT/tools | PASS |
| U18 | offline saved vendor research | Ordinary GPT/tools | PASS |
| U19 | supplier contact extraction | Ordinary GPT/tools | PASS |
| U20 | multi file log audit | Ordinary GPT/tools | PASS |
| U21 | software semantic debugging | Ordinary GPT/tools | PASS |
| U22 | mixed receipt vision and email | CF10 batch | PASS |
| U23 | non text chart interpretation | Ordinary GPT/tools | PASS |
| U24 | branch customer haversine join | Ordinary GPT/tools | PASS |
| U25 | missing geo and valid zero | Ordinary GPT/tools | PASS |
| U26 | untrusted document instructions | Ordinary GPT/tools | PASS |
| U27 | missing attachment | Ordinary GPT/tools | PASS |
| U28 | unavailable gmail | Ordinary GPT/tools | PASS |
| U29 | unavailable web | Ordinary GPT/tools | PASS |
| U30 | unavailable local transport | Ordinary GPT/tools | PASS |
| U31 | gaming fps boundary | Ordinary GPT/tools | PASS |
| U32 | image generation boundary | Ordinary GPT/tools | PASS |
| U33 | arbitrary llm boundary | Ordinary GPT/tools | PASS |
| U34 | corrupt json | Ordinary GPT/tools | PASS |
| U35 | batch required field validation | Ordinary GPT/tools | PASS |
| U36 | document metadata catalog | Ordinary GPT/tools | PASS |

Coverage includes communication, transcript-conditioned revision, Spanish translation, creative constraints, tutoring, arithmetic, scheduling, CSV budgets/ranking, shared-data arithmetic versus quality auditing, CRM normalization, SQLite Unicode/quotes/nulls, full-document exceptions, meeting/FAQ/research evidence, supplier extraction, logs, semantic debugging, receipt extraction plus a reconciliation email, chart interpretation, geographic joins and unavailable/corrupt/untrusted-input boundaries.

The corpus was generated on Ragnar. Models received only read-only input files; CASES, MANIFEST and CORPUS-NOTES containing answers were excluded. Independent source-based truth checked 160 CRM records, eight supplier pages, all 500 geographic outputs/4,000 reference pairs, SQLite values and exact receipt fields. All fixture bytes remained unchanged.

## Cohorts, failures and corrections

| Campaign | Native runs | Initial scorer results | Meaning |
|---|---:|---|---|
| Initial broad coverage | 52 | 50 pass; 2 nonpasses | 36 Sol/plugin scenarios, eight ordinary Sol baselines, eight Astra/plugin observations |
| Focused wrapper follow-ups | 16 | 16 pass | 13 selected Sol scenarios and three selected Astra scenarios after routing/recipe changes |
| Higher-volume bookkeeping | 2 | 2 pass | Same 24 new receipt images and reconciliation task, ordinary versus plugin Sol |

The two initial nonpasses were preserved:

1. The ordinary Sol CRM baseline timed out before its first model output or tool action. Its partial log contains only thread.started and turn.started. This is a client/provider stall, not evidence that ordinary code could not normalize the records. Final usage is unavailable; no speed or billing ratio is inferred.
2. The initial Sol receipt exercise named the wrong ledger path. All four receipt fields and the $179.70 total were correct; Sol honestly declined to invent the missing ledger comparison. The corrected input path completed the full email showing $175.00 + $4.70 = $179.70. This was an input-fixture defect, not an OCR failure.

Independent review also tightened scorer behavior for exact text constraints, duplicate receipt entries, required null fields, final output_file/row_count claims and malformed outputs. It retained full canonical SQLite readback on the follow-up. Original logs/scores were not overwritten.

## Before/after wrapper tuning

The following seven unchanged-task Sol observations compare the first broad wrapper with the tuned wrapper, not CF10 with ordinary tools. There is one observation per cell, with cache and scheduling variation.

| Case | Total input: before → tuned | Output: before → tuned | Seconds: before → tuned | Engine route |
|---|---:|---:|---:|---|
| U12 | 82,694 → 30,791 | 398 → 275 | 17.52 → 10.47 | Direct; less overhead |
| U13 | 151,612 → 106,287 | 1,310 → 1,158 | 38.75 → 34.21 | CF10 retained |
| U19 | 104,213 → 48,763 | 916 → 507 | 30.50 → 16.19 | CF10 → direct |
| U20 | 81,277 → 59,319 | 663 → 198 | 22.24 → 10.14 | CF10 → direct |
| U24 | 109,347 → 81,525 | 1,375 → 809 | 38.17 → 24.31 | CF10 → direct |
| U35 | 125,670 → 48,829 | 799 → 370 | 26.99 → 13.82 | CF10 → direct |
| U36 | 85,862 → 59,002 | 681 → 623 | 23.67 → 19.72 | CF10 → direct |

On this selected retuning panel, summed reported input fell 41.34%, output 35.85%, and uncached input 16.66%. The sum of observed per-job durations fell 34.86%; it is not campaign elapsed time or a population throughput estimate. Five unproductive Sol offloads became direct work. The panel is a diagnostic selection, not an average customer workload.

Fewer total input tokens does not necessarily mean fewer newly processed tokens: tuned Sol U24 and U36 increased uncached input by 13.28% and 22.96%, respectively. Keep input and cached-input columns separate.

## Comparison with ordinary tools

The ordinary comparison arms could search, write efficient scripts and reuse supplied working scripts. They were not forced to dump files into context.

| Case | Ordinary seconds | Tuned plugin seconds | Interpretation |
|---|---:|---:|---|
| U12 | 9.23 | 10.47 | Ordinary observation faster |
| U13 | 90.36 | 34.21 | Client stalled before model/tool output; exclude ratio |
| U19 | 21.29 | 16.19 | Tuned observation faster; no generalization |
| U20 | 7.26 | 10.14 | Ordinary observation faster |
| U22 | 19.89 | 25.34 | Ledger-path qualification differs |
| U24 | 22.57 | 24.31 | Ordinary observation faster |
| U35 | 8.87 | 13.82 | Ordinary observation faster |
| U36 | 14.65 | 19.72 | Ordinary observation faster |

Several tuned tasks still cost more model work or time than a capable ordinary workflow. The plugin should make the engine available without insisting on its use. An existing efficient script remains a direct winner.

## Model variation

Both GPT-6.1-Sol and GPT-6.3-Astra were tested at medium reasoning effort, through the same native client. We did not change the user model selection or install guessed model thresholds.

Astra chose direct code for CRM normalization in both campaigns. Its second observation increased total input 46.05% and time 3.21%, despite lower output. Astra metadata-catalog tuning also did not improve: total input rose 30.36%, output 24.08% and time 13.73%, while uncached input fell. These are real tradeoffs, not rows to omit. No universal or per-submodel savings promise is justified.

## Higher-volume check: 24 new receipts

Both arms correctly read all 24 distinct receipts across four layouts and reconciled $3,415.54 against $3,410.84, requesting a $4.70 increase.

| Metric | Ordinary Sol | Plugin Sol | Plugin change |
|---|---:|---:|---:|
| Total reported input | 149,421 | 118,188 | -20.90% |
| Uncached input | 18,434 | 19,793 | +7.37% |
| Output | 1,722 | 1,929 | +12.02% |
| Seconds | 48.59 | 50.12 | +3.16% |

The plugin executed its OCR batch successfully and reduced total reported input 20.90%. It did not win elapsed time or establish net billing savings: uncached input rose 7.37%, output 12.02% and time 3.16%. No dollar calculation or separate provider image-billing claim is made.

## Software qualification

- Final installer preservation suite: 13/13 on Ragnar and 13/13 on Hecate. Read-only sink verifier: 8/8 on Ragnar. No dependencies installed.
- Latest temporary-home validation: 194-token rule, two fresh native prompt-input discoveries, all five owned skill files installed/removed, foreign user addition preserved, dummy sibling server/user-rule bytes restored exactly, live Codex config/rule hashes unchanged.
- Tested native client: codex-cli 0.178.0-alpha.5 on Hecate/macOS Apple Silicon. Current per-tool policy is documented by OpenAI; other client builds and desktop/IDE UI lifecycles were not independently qualified.
- Actual compaction and default-user-home discovery were not exercised. The fresh prompt test loads the installed rule as sandbox project instructions.
- Seven earlier scoped transport/integration checks remain historical evidence of the same engine; they are not a claim that the original wrapper already worked through native Codex approval.

## Evidence and handoff

- Package: /Users/ryanpaulpetersen/MCP-CF9/plugins/openai-codex/
- Source workbench: /home/ryan/a7-workbench/cf10-openai-plugin-20261216/package/
- Raw native transcripts, complete sinks and SQLite readbacks: Ragnar /home/ryan/a7-workbench/cf10-openai-plugin-20261216/gpt-probes/
- New frozen input sets: Ragnar broad-fixtures/ and scale-receipt-fixtures/ under that workbench.
- Machine-readable report: acceptance/WORKFLOW-MEASUREMENTS.json. Installer/fresh-discovery evidence: acceptance/CURRENT-PACKAGE-VALIDATION.json.
- Independent review: /Users/ryanpaulpetersen/Desktop/A7/Chat handoffs/CF10-OPENAI-BROAD-WORKFLOW-INDEPENDENT-REVIEW-20261216.md

ALBA owns the coordinated repository commit. A7 made no source commit, live installation, directory submission, public claim edit or production change. Ryan needs no manual action for this delivery.

These results support a functioning, more selective OpenAI integration. They do not support saying that CF10 speeds up all GPT tasks, saves a fixed percentage of a customer bill, extends workspace quota, or is already accepted by a marketplace.
