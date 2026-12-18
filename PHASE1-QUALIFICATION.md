# v0.4.0 Phase 1 qualification

Private payload assembled; Phase 2 and publication remain unapproved. This update targets external sealed CF10 >=3.1.0, compact two-tool default, explicit seven-tool benchmarks and CLI fallback. The existing public repository remains at its prior release until an authorized update. ALBA owns coordinated distribution/Phase 2; H5O owns the ledger. Ryan has no manual action for this private assembly.

## Outcomes

420 actual native attempts were retained: 4 setup (2 strict passes), 16 R2 development (original 15/16), 4 refinement (4/4), and 396 qualification. Setup/development/refinement are excluded from qualification benefit comparisons.

| Qualification cohort | Baseline strict | CF10 v0.4 strict | Combined strict |
|---|---:|---:|---:|
| Main | 152/162 | 144/162 | 296/324 |
| Validation | 36/36 | 29/36 | 65/72 |
| Total | 188/198 | 173/198 | 361/396 |

35 qualification failures remain failures. Four timeouts have unknown usage; 392/396 usages are known, and complete all-attempt token totals remain null. Failure categories and unknown run IDs are retained in [the current receipt](acceptance/ACCEPTANCE-RECEIPT.json). All attempted native times are retained; their sums describe session resources, not campaign elapsed time.

Whole-plugin matched strict-success comparisons are primary. All nine main-model median treatment/baseline total-token ratios exceeded 1.0. This panel does not establish general token, time, billing or quota savings. Verified-engine equal-success subsets are descriptive only: main n=28 median token ratio 1.8186; validation n=5 ratio 1.3518. They exclude failing/unverified/direct routes and cannot replace all-attempt accounting. [Independent final analysis](acceptance/FINAL396-REVIEW.md) retains per-model/goal medians, ranges, sample counts and taxonomy.

H07 was reviewed symmetrically across 30 runs: 15 original strict passes, 12 valid outputs differing only in document ID convention, one empty output, one invalid JSONL, one timeout/missing artifact. The ID convention ambiguity is documented; no strict score was promoted or favorable pair added from the posthoc diagnostic. No valid-input engine value defect was established. Invalid arguments, input shape, adapter/option UX, declines and capture failures remain distinct.

## Method and costs

Native Codex CLI sessions used a manual-wrapper injection proxy: both arms disabled automatic skill-catalogue/global CF skill exposure; treatment received the explicit on-demand guide cue and compact MCP, baseline received neither. No HOME override or user-profile edit was used. This qualifies that controlled invocation, not marketplace/plugin-loader discovery.

The frozen standing rule costs 147 o200k tokens; the measured benchmark guide path cue adds 30 (177 total). OpenAI-profile compact tool-list JSON is 212 tokens versus full seven-tool 444. The prior manual integration already filtered to two tools/212 tokens; this comparison does not show a new halving against that prior install. These are static text counts, not provider billing. Whole-turn input+output is an unweighted usage count; cache/reasoning subsets are not added again. Narrow synthetic repeated samples, pair ordering and uncontrolled caches preclude population or cold-cache causal claims.

## Software and integrity

37 focused stub tests passed, zero skips, covering installer ownership/rollback, seal/version selection, compact/full policy and sink/harness contracts. Tests were not rerun unchanged. Separate native Mac checks passed real-engine temporary-home install/removal and portable process startup with two/default and seven/explicit tools. These are separate from model correctness and do not prove live-user installation, real compaction, full UI lifecycle or customer acceptance.

Final native readback matched 153 source pins, 64 sealed payload hashes and five protected pins. All 396 measurements used the same frozen native manifest. No source mutation, disqualifying contamination or evidence integrity issue was observed. [Software evidence](acceptance/NATIVE-SOFTWARE-CHECKS-V0.4.json) retains source receipt hashes.

The qualification package remains untouched. This release assembly preserves every qualified behavior/schema/reference byte; [assembly provenance](acceptance/ASSEMBLY-PROVENANCE-V0.4.json) distinguishes documentation-only changes and the final manifest covers the deliverable. LICENSE remains the exact 1,100-byte MIT body; no proprietary engine is bundled.

## Remaining boundaries

Phase 1 records completed evidence; it is not a recommendation that every model/task use CF10 or a benefit signoff. Frozen model-guidance text mentioning pending model qualification remains unchanged; Phase 2 is still pending, while this report supersedes that wording only for completed Phase 1 evidence. Intended R2 v3.1 engine distribution, ALBA's Phase 2/claims gate and explicit publication authorization remain required. No commit, push, live installation or publication was performed.

Historical v0.3/v2.2.1 evidence remains clearly separate. [Exact historical receipt](acceptance/history/v0.3/ACCEPTANCE-RECEIPT.json). Complete raw streams, generated fixtures and private analysis remain outside this payload on Ragnar.
