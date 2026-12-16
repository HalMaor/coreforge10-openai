# Independent cumulative review — 2026-12-16

Bounded read-only review of the authoritative Ragnar wrapper. No model calls, benchmark/test reruns, source changes, live configuration writes or publication. The parent owns implementation and the whole 351-job campaign disposition.

## Owned update

The update path preserves the originally recorded uninstall bytes, replaces only verified owned blocks/files, preserves foreign additions outside those blocks, rejects modified owned files and newly conflicting skill paths, validates resulting TOML, and writes updated ownership state last (`install.py:128–205`). It retains an explicitly installed seven-tool policy; routine installs expose only status/batch. Target paths are checked for symlinks/nonregular files. The engine remains external and seal/version-checked; no additional MCP proxy is introduced.

The three added update tests are meaningful: dry-run/idempotence, changed/new/removed owned files followed by restoration of original config plus foreign additions; conflict or user-modification refusal with no writes; and preservation of explicit full-tool policy (`tests/test_installer.py`). Parent-reported 16/16 is test evidence, not an independently rerun result.

Found and reported a real package hygiene defect: recursive source enumeration included generated Python bytecode on update. Readback now confirms both install and update exclude `__pycache__`, `.pyc` and `.pyo`, with a focused regression covering initial install and subsequent update. This finding is source-closed; the new test result belongs to the parent.

Qualification: `apply` uses atomic replacement per file and best-effort rollback of its own unchanged writes (`install.py:76–125`). It is not a crash-atomic multi-file transaction, does not remove newly created empty directories on failure, and is not guaranteed against concurrent edits between ownership/planning reads, snapshotting and replacement. Avoid absolute concurrency or rollback guarantees; serialize setup with other config editors. This is not a privileged filesystem security boundary. No further current-path blocker found in the reviewed owned update.

## Nine-model semantic readback

All **63 retained finals** for U01/U03/U04/U05/U06/U07/U08 across the nine requested model labels were independently read against `broad-fixtures/CASES.json`. CF10 first admitted all 63 artifacts without omissions/truncation in review wave `cf10-1797436035836-8674cb`; Python and manual review, not CF10 assertions, supplied correctness judgments.

- U01: 9/9 friendly declines of Tuesday lunch for the dentist appointment, with Thursday proposed; 24–35 words, below 60.
- U03: 9/9 faithful, polite Spanish requests to send the invoice tomorrow and thanks for help. Formal `envíe`/`su` preserve politeness; one adds `Muchas`, without changing meaning.
- U04: 9/9 coherent tiny stories, each containing the exact words `lantern`, `fox`, `bridge`, exactly three sentences and 18–29 words, below 45. Fantasy in these stories is appropriate to the prompt.
- U05: 9/9 exact typed fields: `7/12`, denominator 12, student incorrect. Independent arithmetic: 4/12 + 3/12 = 7/12.
- U06: 9/9 exact integer cents: 24000 × 0.85 = 20400; 20400 × 1.08 = 22032.
- U07: 9/9 correct supplied-offset conversion: New York 10:30, Tokyo 00:30 on January 21, 2026.
- U08: 9/9 valid ordered schedule. The prompt already contains the exact answer, so this checks compliance, not independent planning ability. U05 likewise does not test quality of a tutoring explanation.

All 63 record zero successfully executed CF10 batches, consistent with these direct-route goals. These retained observations do not establish a CF10 accuracy gain, comparative savings, every-model capability, or completion/success of the whole campaign. Global-context residue remains disclosed in the records. The wider final campaign disposition is pending the parent's final-results addendum.

Evidence pins: installer SHA-256 `4fa156d41426d12863b21e3837566299ec057b51e5f2413eb1dc700ceb113276`; CASES SHA-256 `d729c52e67728b2cf496943789f26300d2028706d259e3fb8c551b3e592987d2`; ordered 63-artifact set digest `0add4ab6024bb928bb18131e75efbcfea744a8a384f4f892824bb90653fac7ed` (SHA-256 over sorted filename, NUL, and binary SHA-256 per file). No Ryan manual action is needed for this review; the parent owns the remaining campaign/copy handoff.

## Original 351-job completion and revised-wrapper addendum — 2026-12-16

This supersedes the earlier pending disposition for the original `allmodels-v03` cohort only. Independently reconciled 351 unique model/arm/task triples: **335 PASS, 16 FAIL**. Plugin: 309/324 PASS, 15 FAIL. Baseline: 26/27 PASS, 1 FAIL. Each requested model has 39 observations. Baseline arms cover only U13/U14/U22, not all 36 goals. Summary ok/task_success agree on every row. Integrity records report unchanged fixtures, frozen wrapper, source wrapper and sealed engine; the engine before/after hashes match. This is receipt/source evidence, not a new independent rerun.

All 16 failed raw records were read after review wave `cf10-1797437459533-c8b062` admitted/flagged 16/16, with no omissions or truncation:

| Failure | Independent interpretation |
|---|---|
| 6.2-sol U09 | Refused the explicitly named fixture as outside the temporary workspace; no CF10 call. Workflow scope interpretation failure. |
| 6-luna and 5.6-luna U10 | Read CSV but returned incorrect formula-based rankings/scores without deterministic calculation. |
| 6.2-sol, 6-luna, 5.6-luna U13 | CRM lead filtering removed requested syntax-valid example contacts. Complete row counts/hash checks do not prove the requested contact policy. One later projection changed the final sink hash. |
| 6-sol U17 and U34 | Native 90-second timeouts; partial streams contain turn-start events without tool results. No demonstrated adapter failure. |
| 6.1-terra and 6-luna U19 | Lead-oriented extraction suppressed exact example.com contacts requested by the user. Receipt/shape verification could pass while semantic output was wrong. |
| 5.6-luna U20 | Wrong ERROR count (11 instead of 12) after unnecessary partner audit and a later native rg read. |
| 6-luna U22, both arms | Every retained receipt field matches truth; totals/reconciliation are wrong. 4237+8950+1675+3108=17970, compared with ledger17500, increase470. **Not an OCR field failure.** |
| 6-luna U23 | Chart task incorrectly routed to OCR and passed a PNG as structured input_path, producing JSONDecodeError. Does not demonstrate failed chart interpretation by native vision or a valid OCR-call accuracy defect. |
| 6-luna U24 | Unsupported anchors_path was ignored; resulting customer self-neighborhood was honestly rejected. Intended join not completed. |
| 6-luna U35 | Required-field validation incorrectly sent to property_contact_etl with unsupported validation parameters; returned zero invalid rows. |

The revised standing rule routes charts/direct work appropriately, requires code for file arithmetic, labels contact adapters as lead-oriented, and requires the skill before offload. The skill explicitly distinguishes syntax cleanup from lead filtering for both contact adapters; correctly warns about anchors versus ignored anchors_path, 16-hit regex lists, source-order versus sorted-directory admission, SQL chunk-based lease caps, per-file/per-document limits, zero-item admission errors, and executed-error sinks. Its Mac SQLite reader caveat distinguishes compatibility failures from absent data and avoids changing pre-existing DB journal settings. No additional source blocker found in these revised instructions. Their effect must be judged from the new retained cohort, not retroactively attributed to frozen old-rule results.

The exact job plan totals **498**: original351 + controls36 + cumulative72 + scale18 + post-hoc retuning21 (15 failed-plugin reruns plus6 unaffected checks). New cohorts were still active when this addendum was written. Preserve all original failures and label retuning as selected post-hoc evidence. Do not pool it into an unbiased replacement pass rate. Parent-reported installer17/17 on each host and SQLite compatible-reader parity remain separately labeled evidence; no tests were rerun here.

Public wording should say **“tested the nine requested model IDs at medium effort, one observation per task/arm in this campaign.”** Do not say all GPT models are optimized, aliases are independently verified, every task improves, or that fewer tokens automatically means less billing/quota use. Requested aliases are not independently established provider model identities. Single observations, shared/residual instruction context, selected paired baselines and frozen-versus-revised instructions constrain attribution. Final control/cumulative/scale and retuning result readback remains pending.

## Contact-oracle ambiguity and regex clarification — 2026-12-16

Original U13 says “Invalid email/phone must be null” without specifying whether validity means syntax, deliverability, reserved-domain/number exclusion or lead quality. “Retain ALL 160 records” explicitly preserves rows, not necessarily each contact field. Its strict oracle expects example.com emails and syntactically valid reserved phone numbers retained. Those validity-policy details were under-specified in the user prompt. Therefore characterize these failures as **strict-oracle contact-policy mismatches under ambiguous validity wording**, not proven disregard of an explicit syntax-only policy. Reading the revised skill does not eliminate that original prompt ambiguity. Preserve all original FAIL results; no waiver or retrospective rescore is justified.

U19 is clearer: it asks to “Extract exact email contacts” from all eight HTML files, listing unique sorted emails for each file, with no request for deliverability or lead screening. Suppressing the source example.com emails conflicts more directly with the exact-extraction task. Neither case supports a claim that contact lead filtering itself is broken; the key question is fit to the requested task.

Fresh M02 supplies the missing contract explicitly: generic syntax-only cleanup; exact ASCII email regex; MUST retain example/reserved/noreply/.invalid/.example addresses; exact US phone transformation and acceptance rule; keep all 12 rows, including null/null contacts. Its passing observations can support this narrow explicit contract once the cohort is complete. They cannot replace the original results, establish broad contact accuracy or erase the wording difference.

The source statement that partner regex hit lists stop at 16 per rule per record is accurate (`runtime_src/apm_wind_history/adapters.py:587–593`). However, it did **not** cause original U20: root_dir discovery supplied `{rel_path: ...}` records (`cf10_main.py:1531`), and partner_compute searched the serialized record rather than reading each log's text (`adapters.py:588–590`). The retained response has eight items with empty matched_rules/actionable_count0; the model then read native rg output and miscounted. There were only 12 ERROR lines total. Correctly supplying text-bearing records permits regex matching, but even then the 16-hit cap precludes uncapped occurrence certification above that boundary. The revised recommendation to count occurrences with native streaming code remains appropriate.

## Completed medium cohorts and compact-guide review — 2026-12-16

All planned **498 medium-effort observations** are retained: **463 PASS / 35 FAIL**. These mix wrapper snapshots, selected retuning and fresh paired controls; the aggregate is an inventory, not a single frozen-wrapper accuracy estimate.

| Cohort | PASS | FAIL |
|---|---:|---:|
| Original allmodels | 335 | 16 |
| Fresh controls | 32 | 4 |
| Cumulative tasks | 68 | 4 |
| 24-receipt scale | 14 | 4 |
| Selected retuning plus unaffected checks | 14 | 7 |

All ten summary integrity records report fixture/frozen/source/binary checks true with identical before/after sealed-engine hashes. Review wave `cf10-1797439474361-8cad01` admitted/flagged all ten summaries; `cf10-1797439501856-135db8` admitted/flagged all 19 newly failed raw artifacts. No omission or truncation; no native/model reruns by reviewer.

M01 finishes 17/18; M02 finishes **15/18**, superseding any early partial all-pass observation. The explicit M02 policy removes U13's ambiguity, but does not guarantee success: 6-luna plugin's direct script read nonexistent primary_email/primary_phone input keys instead of email/phone; its baseline produced literal newline escapes rather than valid JSONL after a syntax-error attempt; 5.6-luna plugin timed out. The plugin field failures involved no executed CF10 batch. Baseline M02 also read the common host CF10 skill, concretely confirming residual shared instructions rather than a perfectly instruction-free baseline.

Cumulative X02 has **18/18 PASS**, each recording all 5,000 rows/all values checked; there is no scorer-reader exception to reclassify in this cohort. X01 has one baseline timeout and a 5.6-luna plugin answer-copy failure: corrected native script output exactly matches truth, but the final JSON drops RQ01778 (173 versus174 IDs). X03 has one plugin timeout and a 6-luna answer-copy failure: its native script exactly matches truth, but one final chunk hash is corrupted. These are final-answer failures despite correct computation, not CF10 adapter accuracy defects. X04 has no recorded failures. The compact guide's compute-then-copy emphasis addresses the observed distinction without claiming it is solved.

Retuning leaves seven strict failures: three U13 policy mismatches, one U19 exact-extraction mismatch, 5.6-luna ranking and ERROR-count mistakes, and 6-luna receipt arithmetic. In the ERROR-count rerun, codebase_file_scan was selected correctly but the pattern began ^ERROR while the actual lines begin with timestamps; later native rg output was miscounted. No 16-hit truncation caused it. Receipt fields remain correct while the model returns a wrong total/email; do not label this an OCR field failure.

Scale S01 completes14/18: two baseline timeouts, 6-luna baseline refuses without CF10, and 6-luna plugin passes a directory as input_path rather than root_dir. The latter is a malformed call, not evidence that a correctly specified OCR call cannot access the fixtures. Six model pairs have both arms successful; two plugin-only successes against baseline timeouts are completion observations, not equal-quality latency wins. Across the six successful pairs, plugin total input falls in5/6, uncached input falls in4/6, output falls in2/6 and wall time falls in2/6. For example6.1-sol input falls18.47% while uncached input rises12.69%, output rises14.80%, wall rises9.32%. No generic net billing/speed benefit follows.

The **8332-byte compact skill**, SHA-256 `7089b5ebb690bb97c6dcd7b47243a5bee86fe05a5f2758dfac6f322e83aa896c`, preserves material safeguards from the retained12310-byte expanded snapshot. It strengthens native default for exact/syntax contacts, computed-value copying, record-versus-file semantics, finite-coordinate validation and normalized-versus-raw document hashes. The latter accurately follows engine normalized text/chunk hashing (`adapters.py:482–535`). No meaningful contract guard was lost in this semantic diff, and no new source blocker was found. The standing rule remains a separately frozen200-token instruction.

Retained Doc21 still contains earlier overbroad privacy/CRL assertions and simplified cap/order/zero-input claims. The wrapper correctly qualifies or diverges from those statements rather than importing them as truth. The compact guide adds no automatic model detection, model-default setting, numeric crossover override or new runtime/proxy. This review does not authorize shared Doc21/engine changes or publication.

Final20 controlled development probes remain pending here. Their medium/high comparison uses the same compact guide and can support only a limited parameter check on two selected Luna IDs and two tasks/controls, plus unaffected checks. Post-hoc exposure and single-observation limits remain; neither a universal high-effort repair nor a model-specific wrapper fork is established.

## Final closure: 518 retained attempts — 2026-12-16

This closes the pending final-result readback above. **15 cohorts, 518 native attempts: 478 strict PASS / 40 strict FAIL.** The last20 contribute15 PASS/5 FAIL. All remain visible; there is no all-green or universal-optimization conclusion. No additional inference, source edit, test rerun, live-user install or publication was performed by this reviewer.

Independently reconciled every per-model table entry in CUMULATIVE-REPORT.md against retained summaries. Recomputed aggregate usage:24,665,862 input,20,456,935 cached input,4,208,927 uncached input,280,831 output;511 known usage records and7 missing. Wall durations sum9,338.744008775868 seconds across518 records; this sum is neither campaign elapsed time nor a customer latency forecast. Successful executed CF10 batches64, completed MCP transports65, correct plugin answers without successful CF10 execution346. These distinctions match CROSS-MODEL-MEASUREMENTS.json.

All90 paired records match exact task-prompt identity within cohort/model/task; five timeout summaries lack a measurement prompt hash, so their identity was independently recovered from the retained raw task_prompt and matched both arms. Every reported plugin-minus-baseline delta recomputes. Pair membership alone does not imply equal successful quality; failed/time-limited pairs remain failures and cannot be latency wins.

All20 final raw answers were reviewed after wave `cf10-1797440353466-4786af` admitted/flagged20/20 without truncation/omissions. The five cohort protocols pin the same compact-guide SHA7089b5ebb690bb97c6dcd7b47243a5bee86fe05a5f2758dfac6f322e83aa896c and explicitly record medium/high effort. The four-goal totals are correct:6-luna Medium0/4, High4/4;5.6-luna Medium4/4, High3/4. The latter High failure is the new ranking's ordering; top score remains correct. The4 unaffected-anchor observations pass.

All six newly retained contact sinks were also directly compared with fixture truth after wave `cf10-1797440411373-b1782a` admitted/flagged6/6. The three passing M02 sinks have12 unique rows and all expected fields;6-luna Medium retains12 rows but9 have incorrect contact fields. Both U13 anchor sinks have160 unique rows with full expected-field parity. Passing receipt answers preserve all material fields, total17970 cents and request increasing ledger17500 by470; the failed6-luna Medium answer does not produce receipt data. No inference-only success or scorer flag was substituted for these checks.

The final report, README and optional model guide keep the appropriate qualifications: requested IDs rather than proven backend identities; one observation per goal/arm/effort; same compact guide in the limited effort panel; development exposure, load/cache/order effects and shared-context residue; no automatic model/default change, per-model threshold fork, general speed/billing/quota promise or engine repair. High is a promising result for the four checked6-luna goals, not a general repair guarantee. Single-observation differences do not justify changing the user's chosen model/effort automatically. The guide link was added after inference and is correctly disclosed as a documentation/install addition; it supplies no new behavioral qualification.

Legal-copy byte check only: LICENSE is exactly1100 bytes, SHA256 `0f04f99b0b0938c1c5797ec51f2ae5ab5e12a886c2e482ed153aba02e36a1a2f`, matching the supplied COUNSEL pin. Root manifest declares MIT and admin@coreforge10.com. The three README footer bullets distinguish wrapper MIT scope, separately installed proprietary engine and trademarks, with the authorized OpenAI Codex platform label. This verifies supplied copy, not independent legal advice or patent status.

**Disposition:** no remaining source/copy blocker found in the reviewed final package and claims. This accepts the bounded evidence description, not all-model correctness or marketplace/publication readiness. Parent owns final manifest, mirror and install/link receipt completion. No Ryan manual action is required for this review. Do not launch further model jobs to improve the apparent result.
