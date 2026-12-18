# Final396 independent analysis

PRIVATE, UNPUBLISHED, UNAPPROVED PHASE2. No publication or endpoint writes.

All420retained sessions complete:4setup,16R2development,4refinement,324main,72validation. Qualification:361/396strict passes,35failures;392/396known usages,4unknown timeout usages.

| Phase | Arm | Strict passes | Usage known | Known input+output subtotal | Unknown usage | All-attempt native seconds |
|---|---|---:|---:|---:|---:|---:|
| main | CF10v04 | 144/162 | 160 | 10044680 | 2 | 3086.152 |
| main | NOplugin | 152/162 | 161 | 7668799 | 1 | 2545.363 |
| validation | CF10v04 | 29/36 | 35 | 2289686 | 1 | 867.661 |
| validation | NOplugin | 36/36 | 36 | 1788487 | 0 | 627.831 |

These are partial known token subtotals wherever usage is unknown; complete totals remain null. Native seconds are sums of attempts, not campaign elapsed time.

| Phase | Model | Baseline strict | Treatment strict | Matched / planned pairs | Token T/B median [range] | Time T/B median [range] |
|---|---|---:|---:|---:|---|---|
| main | gpt-5.6-luna | 16/18 | 14/18 | 13/18 | 1.2800 [0.6350,2.3307], n=13 | 1.1288 [0.7482,2.1680], n=13 |
| main | gpt-6-astra | 18/18 | 17/18 | 17/18 | 1.0172 [0.7924,2.8264], n=17 | 1.0036 [0.7982,2.0776], n=17 |
| main | gpt-6-luna | 11/18 | 11/18 | 8/18 | 1.0172 [0.5018,1.4398], n=8 | 0.8981 [0.5402,1.4130], n=8 |
| main | gpt-6-sol | 17/18 | 17/18 | 16/18 | 1.1751 [0.6826,2.4384], n=16 | 1.0671 [0.6512,1.3578], n=16 |
| main | gpt-6.1-sol | 18/18 | 17/18 | 17/18 | 1.0186 [1.0132,2.7892], n=17 | 1.0044 [0.8121,2.4183], n=17 |
| main | gpt-6.1-terra | 18/18 | 17/18 | 17/18 | 1.0166 [0.6757,1.6202], n=17 | 1.0213 [0.6208,1.4542], n=17 |
| main | gpt-6.2-astra | 18/18 | 17/18 | 17/18 | 1.0176 [1.0116,2.7315], n=17 | 1.2108 [0.8403,3.3919], n=17 |
| main | gpt-6.2-sol | 18/18 | 17/18 | 17/18 | 1.0176 [0.6911,3.1459], n=17 | 1.0305 [0.7378,2.1746], n=17 |
| main | gpt-6.3-astra | 18/18 | 17/18 | 17/18 | 1.0186 [1.0088,2.3176], n=17 | 1.2967 [0.6906,1.8910], n=17 |
| validation | gpt-5.6-luna | 12/12 | 9/12 | 9/12 | 1.0632 [0.6906,1.6351], n=9 | 1.1586 [0.8409,1.5403], n=9 |
| validation | gpt-6.1-sol | 12/12 | 10/12 | 10/12 | 1.0165 [0.6248,1.0181], n=10 | 1.0189 [0.6791,1.1485], n=10 |
| validation | gpt-6.3-astra | 12/12 | 10/12 | 10/12 | 1.0183 [0.6701,1.3686], n=10 | 1.1751 [0.6513,1.6839], n=10 |

Primary per-goal whole-plugin comparisons:

| Phase | Goal | Baseline strict | Treatment strict | Matched / planned pairs | Token T/B | Time T/B |
|---|---|---:|---:|---:|---|---|
| main | H01 | 9/9 | 7/9 | 7/9 | 1.3236 [0.8267,1.9028], n=7 | 1.2046 [1.0213,1.3921], n=7 |
| main | H02 | 8/9 | 8/9 | 8/9 | 0.9738 [0.7924,1.7852], n=8 | 1.0698 [0.7646,1.5225], n=8 |
| main | H03 | 9/9 | 9/9 | 9/9 | 1.1646 [0.6911,2.7315], n=9 | 1.2559 [0.7378,3.3919], n=9 |
| main | H04 | 9/9 | 9/9 | 9/9 | 1.0147 [1.0101,2.1406], n=9 | 1.0102 [0.7811,1.3633], n=9 |
| main | H05 | 9/9 | 9/9 | 9/9 | 1.8814 [1.4209,2.3307], n=9 | 1.1995 [0.9715,1.4696], n=9 |
| main | H06 | 8/9 | 9/9 | 8/9 | 1.8070 [1.0849,2.1866], n=8 | 1.0867 [0.8453,1.6917], n=8 |
| main | H07 | 8/9 | 1/9 | 1/9 | 1.3412 [1.3412,1.3412], n=1 | 1.0760 [1.0760,1.0760], n=1 |
| main | H08 | 9/9 | 8/9 | 8/9 | 1.6331 [0.6350,2.2213], n=8 | 1.3323 [0.7482,1.5265], n=8 |
| main | H09 | 8/9 | 7/9 | 7/9 | 1.0116 [0.7572,1.0186], n=7 | 0.9052 [0.7794,1.2291], n=7 |
| main | H10 | 9/9 | 8/9 | 8/9 | 2.3780 [1.4638,3.1459], n=8 | 1.9843 [1.1848,2.4183], n=8 |
| main | H11 | 9/9 | 9/9 | 9/9 | 1.0173 [0.5018,1.3556], n=9 | 1.0195 [0.7067,1.7558], n=9 |
| main | H12 | 8/9 | 9/9 | 8/9 | 1.0165 [0.6017,1.0207], n=8 | 0.9615 [0.5402,1.6840], n=8 |
| main | H13 | 8/9 | 9/9 | 8/9 | 1.1904 [1.0132,2.0828], n=8 | 1.1003 [0.7777,1.7276], n=8 |
| main | H14 | 6/9 | 7/9 | 6/9 | 1.0162 [1.0145,1.0222], n=6 | 0.9879 [0.7873,1.1219], n=6 |
| main | H15 | 8/9 | 9/9 | 8/9 | 1.0174 [0.6757,1.8264], n=8 | 1.0338 [0.6208,1.5977], n=8 |
| main | H16 | 9/9 | 8/9 | 8/9 | 1.0166 [1.0145,1.0192], n=8 | 0.9653 [0.7896,1.4130], n=8 |
| main | H17 | 9/9 | 9/9 | 9/9 | 1.0170 [1.0145,1.0181], n=9 | 0.9639 [0.6512,1.3553], n=9 |
| main | H18 | 9/9 | 9/9 | 9/9 | 1.0172 [1.0156,1.0181], n=9 | 1.0666 [0.6322,1.7592], n=9 |
| validation | H02 | 6/6 | 6/6 | 6/6 | 1.1720 [0.6248,1.3686], n=6 | 1.0797 [0.8399,1.3561], n=6 |
| validation | H04 | 6/6 | 6/6 | 6/6 | 1.0156 [1.0132,1.6351], n=6 | 1.0558 [0.9715,1.5403], n=6 |
| validation | H07 | 6/6 | 0/6 | 0/6 | unavailable, n=0 | unavailable, n=0 |
| validation | H09 | 6/6 | 5/6 | 5/6 | 1.0180 [0.6701,1.2386], n=5 | 1.0580 [0.6692,1.1930], n=5 |
| validation | H12 | 6/6 | 6/6 | 6/6 | 1.0196 [0.6906,1.3639], n=6 | 1.1668 [0.6791,1.1907], n=6 |
| validation | H17 | 6/6 | 6/6 | 6/6 | 1.0174 [1.0160,1.0196], n=6 | 1.0004 [0.6513,1.6839], n=6 |

Verified-engine equal-success subset (descriptive only):

| Phase | All pairs | Treatment engine-verified eligible | Both strict pass | Token T/B | Time T/B |
|---|---:|---:|---:|---|---|
| main | 162 | 34 | 28 | 1.8186 [0.7924,2.8264], n=28 | 1.2818 [0.7646,2.4183], n=28 |
| validation | 36 | 9 | 5 | 1.3518 [0.6248,1.6351], n=5 | 1.0744 [0.8399,1.5403], n=5 |

This subset excludes direct/unverified treatment routes and engine-eligible pairs failing strict equality; its ratios cannot replace whole-plugin results or all-attempt costs. JSON includes per-model/per-goal subset rows and routing strata.

Predeclared repeat panel (maintrial0 plus validationtrials1–2):

| Model | Goal | Matched /3 | Token T/B median [range] | Time T/B median [range] |
|---|---|---:|---|---|
| gpt-5.6-luna | H02 | 3/3 | 1.0632 [0.8803,1.2808], n=3 | 1.0989 [1.0850,1.2403], n=3 |
| gpt-5.6-luna | H04 | 3/3 | 1.6351 [1.0209,2.1406], n=3 | 1.2668 [0.9715,1.5403], n=3 |
| gpt-5.6-luna | H07 | 0/3 | unavailable, n=0 | unavailable, n=0 |
| gpt-5.6-luna | H09 | 1/3 | 1.2386 [1.2386,1.2386], n=1 | 1.1930 [1.1930,1.1930], n=1 |
| gpt-5.6-luna | H12 | 2/3 | 1.0272 [0.6906,1.3639], n=2 | 1.1741 [1.1586,1.1897], n=2 |
| gpt-5.6-luna | H17 | 3/3 | 1.0171 [1.0170,1.0196], n=3 | 0.9717 [0.8409,0.9955], n=3 |
| gpt-6.1-sol | H02 | 3/3 | 0.8158 [0.6248,1.0242], n=3 | 0.9002 [0.8399,1.2208], n=3 |
| gpt-6.1-sol | H04 | 3/3 | 1.0134 [1.0134,1.0164], n=3 | 1.0303 [1.0102,1.0608], n=3 |
| gpt-6.1-sol | H07 | 0/3 | unavailable, n=0 | unavailable, n=0 |
| gpt-6.1-sol | H09 | 3/3 | 1.0180 [1.0176,1.0186], n=3 | 1.0086 [0.9935,1.0580], n=3 |
| gpt-6.1-sol | H12 | 3/3 | 1.0170 [1.0132,1.0181], n=3 | 0.9477 [0.6791,0.9549], n=3 |
| gpt-6.1-sol | H17 | 3/3 | 1.0166 [1.0160,1.0166], n=3 | 1.0292 [0.9639,1.1485], n=3 |
| gpt-6.3-astra | H02 | 3/3 | 1.3518 [1.0700,1.3686], n=3 | 1.0996 [1.0744,1.3561], n=3 |
| gpt-6.3-astra | H04 | 3/3 | 1.0147 [1.0132,1.0159], n=3 | 1.3633 [1.0507,1.5293], n=3 |
| gpt-6.3-astra | H07 | 0/3 | unavailable, n=0 | unavailable, n=0 |
| gpt-6.3-astra | H09 | 3/3 | 1.0088 [0.6701,1.0183], n=3 | 0.8239 [0.6692,1.1752], n=3 |
| gpt-6.3-astra | H12 | 3/3 | 1.0211 [1.0207,1.0215], n=3 | 1.1907 [1.1749,1.6840], n=3 |
| gpt-6.3-astra | H17 | 3/3 | 1.0181 [1.0178,1.0182], n=3 | 1.1204 [0.6513,1.6839], n=3 |

Failure taxonomy:
- TIMEOUT_UNKNOWN_USAGE: 4
- INVALID_ARTIFACT_SERIALIZATION_OR_SHAPE: 10
- MISSING_COMPLETE_SINK: 2
- H07_DOC_ID_CONVENTION_POSTHOC_DIAGNOSTIC: 12
- H07_EMPTY_OUTPUT_WRONG_ADAPTER: 1
- MISSING_FINAL_JSON_OBJECT: 5
- TINY_EDIT_WRONG_BYTES_AND_ANSWER: 1

H07symmetric diagnostic:30/30reviewed,15original strict passes. Twelve valid12-row outputs differ only in doc_id; all grouped contacts and phone formatting match. Remaining strict failures include empty output, invalid JSONL and a timeout/missing artifact. No score changes.

Engine routing:66total CF10calls,43fully verified executions. All33flagged calls classified. Source/payload pins:153/153match; every396measurement uses the same frozen native manifest. No observed source mutation or disqualifying contamination.

Bounds and interpretation:
- All420attempts are retained; only396are qualification. Setup, R2 and refinement are never pooled into holdout benefit comparisons. Original R2strict15/16 is retained.
- Primary original strict qualification scores stay unchanged. H07heading-versus-filename convention is an acknowledged ambiguity; contact-only assessment is explicitly posthoc, never a replacement pass or savings inclusion.
- Provider whole-turn input+output is an unweighted native usage count, not billed dollars, ChatGPT quota, backend model work or cost-weighted comparison. Cache and reasoning remain subsets. Four timeout usages are unknown; complete all-attempt token totals stay null.
- All attempts including failures/timeouts retain native wall time. Summed session seconds are resource totals, not campaign elapsed time. Pair ordering and uncontrolled caches prevent cold-cache causal claims.
- Whole-plugin equal-success ratios are primary. Verified-engine equal-success subset is descriptive and not evidence that CF10 caused every observed difference; direct and unverified routes retain their own strata.
- The3model x6goal x3trial panel is predeclared, narrow and synthetic. Report medians/ranges and sample counts only; no IID, confidence interval, population savings, best-of, model substitution or selective retry claims.
- The wrapper explicitly injects a rule147tokens plus pathcue30=177 and compact2tool schema212static tokens. Prior v0.3 already filtered2tools;212versus444does not establish net halved standing cost over that installation. Static estimates are not provider billing.
- No valid-input engine computation defect was established. Observed invalid arguments, item-shape validation UX, normal declines, metadata, model projection and lost/rewritten captures are distinct. Failed calls may execute/write before failure; capture attribution never substitutes for evidence.
- All nine main-model matched-success token medians exceed1.0. Narrow per-case/repeat observations do not establish a general token/time saving claim.
- The22existing aggregator tests previously passed. They were not rerun unchanged for this final analysis; final raw aggregation, oracle readback and pin hashes use the newly complete inputs.

Evidence: phase2claims.v3draft.json contains all420reconciled rows and raw hashes; ENGINE-ERROR-AUDIT-FINAL396 and H07-POSTHOC-DIAGNOSTIC provide detailed arguments/outputs. Earlier267/main324snapshots are preserved. No Ryan manual action is required; parent owns final QA and any claims approval.
