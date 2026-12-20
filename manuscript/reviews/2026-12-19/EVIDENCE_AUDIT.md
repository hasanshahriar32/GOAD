# CertGraph evidence and revision log

Review opened 19 December 2026 in Dhaka against commit `ca21896`. Both the complete manuscript and the focused submission share the same title and evidence. The two documents count as one study.

## Questions fixed before the new checks

1. Does the main gain in forced links require global search? Compare each assignment method with iterated row and column singleton elimination on **the identical domains**, using no labels for inference. Compare actual pairs, including wrong ones, rather than aggregate counts alone. A successful simpler rule weakens an algorithmic novelty claim.
2. Was a definite link ever withdrawn? Separate the recorded backfill from a retrospective delivery-order test. For every issuance in each of the six batches, initially withhold the issuance and its export. Restore them in both orders. Score all four uses after each change. Report the delayed parent separately from the other three uses. Equal-time projections cannot establish actual arrival order or delay.
3. Can the raw and anonymous paths reproduce the reported counts? Check selected evidence against the compact projections. Check what the anonymous archive actually lets a reviewer reproduce. Count independent collections, repeated observations and designed perturbations separately.
4. Did prose changes alter mathematical conditions, denominators, causal claims or the scope of the negative findings? Compare the active source, compiled text, implementation, saved outputs and earlier prose. Prefer evidence over either version of the wording.

These are retrospective diagnostics devised after reading the paper. They were not preregistered. No new enterprise observations or participant judgments are implied.

## Findings from the original records

- The three existing offline suites passed 78, 9 and 8 tests. The verifier checked 72 signed requests, 24 transfer leaf signatures, 53 self uses, 13 administrative uses and six certificate-bound rejections. It also found 18 later CA supplements. Those 18 were all successful uses in the updated-build matrices. Complete-case analysis at collection time would discard every success there.
- Recounting the 54 original Security exports reproduced the [census](../2026-11-30/capture_inventory/results.json) byte for byte. The 1,436 event 4768 records comprise 1,364 successful type-2 requests, 66 successful certificate authentications and six failures lacking certificate identifiers. The rejected certificates were identified through KDC System records. The failed Security events alone cannot identify them.
- Regeneration from the selected records exactly reproduced the 504 [decisions](../2026-11-29/capture_replay/results.json). The original unfiltered CA exports reproduced [the selection audit](../2026-11-29/capture_replay/export_audit.json). Regenerating the projected mask inputs and running the actual transpositions through the engines reproduced [all 25 grid cells](../2026-12-01/results.tsv) and [all nine integrity rows](../2026-12-01/bridge_integrity.tsv). These are independent computations on shared observations.
- The stored evidence-value and streaming verifiers passed. They inspect labels, saved outputs and consistency. They do not attest to elapsed time, source integrity or independence of the simulator.

## Results of the additional comparisons

| Input | What the simpler rule found | What full assignment added |
| --- | --- | --- |
| All 65,536 labelled four-by-four bipartite graphs | The same 78,864 forced edges across all 37,823 feasible graphs | Extra candidate pruning on 540 graphs. The 27,713 infeasible graphs were excluded before comparing forced pairs. |
| All 1,536 crossed masks, compatible domains | Identical 1,032 forced decisions | Smaller candidate sets on 36 snapshots |
| Same masks, strong matches first | Identical 1,944 forced decisions | Smaller candidate sets on 36 snapshots |
| 144 transpositions with one hidden use | Identical 288 correct and 288 wrong decisions | No difference in candidate sets |

The simpler rule repeatedly fixes a sole entry in a row **or column** and removes both endpoints. It still assumes a bijection. A per-use rule has no such constraint. The [enumeration](forced_links.py) includes an explicit feasible five-by-five counterexample. This establishes a boundary for the small design, with no claim that the graph fact is new. See [counts](forced_links.json).

Across 24 staged delivery choices per order, the reference withdrew and restored three correct links per choice when the issuance arrived before its CA row. With the opposite order, it withdrew none. The strong join withdrew none in either order. The delayed parent's own use resolved only at the final stage. No wrong definite links occurred. The [incremental replay](delivery_order.py) checks the engine's withdrawal signal and compares each stage with guarded SQL. The anonymous equality projection and the independently replayed selected records yielded byte-identical [results](delivery_order.json). This is evidence of instability under delayed information. It cannot establish a net accuracy benefit or the frequency of delivery orders.

## Distribution audit

An unauthenticated GitHub request returned the thesis branch at the reviewed commit and its selected-evidence manifest with HTTP 200. The manifest SHA-256 was `b3ab9c2b6e47bddc6f62e0cd439661877d4cfceeefb96a750ed7fa7e6c009cce`. All 219 local files matched the tracked commit, including 72 public certificates, 72 signed requests, 72 selected evidence files, one CA certificate, the roster and the manifest. Original capture files are also tracked. A separate [archive restriction record](../../release/2026-11-14-v0.2.0/ACCESS_RESTRICTION.json) describes Zenodo. A restricted deposit does not control other copies. Review publication scope and rights before submitting. No visibility or sharing settings were changed.

## Additional comparator after the first two checks

Reviewing the omission control suggested a simpler question. Can a rule accept a direct match and still keep weak candidates when it cannot resolve a use? The [direct-match comparator](direct_match.py) accepts a unique strong match in the absence of relevant conflict. Otherwise it retains the guard's candidates and defers. It never declares a weak singleton definite. This analysis was added after reading the results. It is exploratory.

| Condition | Correct | Wrong | Deferred | Retained | Candidate pairs |
| --- | ---: | ---: | ---: | ---: | ---: |
| All 96 CA masks | 192 | 0 | 192 | 384 | 672 |
| Single CA omission subset | 72 | 0 | 24 | 96 | 96 |
| Reuse controls | 288 | 0 | 0 | 288 | 288 |
| Missing-parent controls | 72 | 0 | 24 | 72 | 96 |
| 144 transpositions | 216 | 216 | 144 | 360 | 1,008 |
| 432 synthetic histories | 292 | 0 | 140 | 404 | 646 |
| Same histories, guard | 260 | 0 | 172 | 404 | 857 |
| Same histories, strong SQL | 292 | 0 | 140 | 292 | 292 |

The [result file](direct_match.json) reports paired outcomes on the saved domains. Its score separates retention, decision and number of candidates. In the synthetic grid it resolved 32 more than the guard and removed 211 pairs at the same retention. The one-omission subset is included in the first row. A corrupted direct binding can still cause a confident error. No rate generalizes to a deployment without a model of how often faults, omissions and reuse occur.

## Corrections after comparing sources

The difference between `024ccde` and `ca21896` covered 13 active section files. Several problems were already present before the rewriting. File history can establish that a sentence changed, but cannot determine why a scientific error arose.

| Text at risk | Evidence checked | Correction |
| --- | --- | --- |
| The fourth link in the opening example | [CA masks](../2026-11-29/capture_replay/closed_batch/local_exclusion.json) | Separate one missing export from one redacted use. Only the second example isolates added value from the batch assumption. |
| Definite order in the identity replay | [Projection](../../scripts/replay_transfer_evidence.py) and [engine](../../../thesis_research/src/lineage_constraints/engine.py) | Equal bounds make every pair pass the order condition. Identity decisions cannot authenticate chronology. An externally supplied order edge may itself be wrong. |
| Verified labels and rejection counts | [Verifier](../../scripts/verify_public_certificate_evidence.py) and original census | State which channels supply rejection evidence, which label fields overlap the inputs, and which KDC omissions were introduced after capture. |
| Interpretation of the synthetic confirmation | [Saved counts](../../../thesis_research/results/lineage_constraints/2026-11-10/confirmation/results.json) | 2,000 histories, 1,804 true observed links, 1,007 reference resolutions, 1,787 true retained, 1,345 point-time resolutions, 539 true overlaps. The baseline resolves more and retains fewer. |
| Rollback and missing fields | [Observation model](../../sections/02_threat_model_and_blindspots.tex) | State equality for the restored projection only. Remove the universal lifetime, global snapshot and general SAN assertions. |
| Learned shortcut and gate | [Matched evaluation](../2026-11-14/extended_validation/bilinear_verification.json) | Restrict the gradient argument to its assumptions. Mark shortcut dependence as a hypothesis. Separate scalar sigmoid gating from ELU. Identical hard classifications give no evidence of superiority. |
| Interdiction proof and reported objective | [Appendix B](../../sections/appendix_b_interdiction.tex) and [assigned objective](../../scripts/compare_interdiction_baselines.py) | Specify the zero-penalty comparison, admissible edges, rational bit costs, arbitrary-pairs reduction and common-target exception. Replace stale section and figure references. |
| Legacy streaming | [Saved results](../../../thesis_research/results/phase3/cipg_stress_test_results.json), [scorer](../../../thesis_research/src/phase3_cipg/benchmark_suite.py) and [compressor](../../../thesis_research/src/phase3_cipg/models.py) | Delete the per-event false-positive column. Its numerator counts windows and its denominator subtracts attacks from events. Remove the unsupported 4887 row. At 48 instances, 58.33% implies 28 hits, which cannot give 88.24% precision with any integer number of false alarms. No corresponding row occurs in the saved stress output. Distinguish traced allocations, evaluation time, whole-run time and counts of elements. Remove the claim of lossless query preservation. |

## Reproduction

Run from the project root. The first command also runs from the extracted reviewer archive using only Python 3.10 or later. Original-capture checks require the collection tree. The certificate verifier requires the project's cryptography dependency.

```sh
R=manuscript/reviews
E=manuscript/release/2026-11-14/public_live
C=thesis_research/data/lineage_live/2026-11-10
D="$R/2026-12-19"
K="$R/2026-11-29/capture_replay"
T=$(mktemp -d)
python3 -B "$R/2026-12-01/verify_replay.py"
.venv/bin/python -B "$D/delivery_order.py" --evidence "$E" > "$T/delivery.json"
cmp "$T/delivery.json" "$D/delivery_order.json"
.venv/bin/python -B manuscript/scripts/verify_public_certificate_evidence.py "$E"
.venv/bin/python -B manuscript/scripts/replay_transfer_evidence.py "$E" "$T/replay.json"
cmp "$K/results.json" "$T/replay.json"
.venv/bin/python -B manuscript/scripts/audit_replay_exports.py "$E" "$C" "$T/replay.json" > "$T/exports.json"
cmp "$T/exports.json" "$K/export_audit.json"
python3 -B "$R/2026-11-30/capture_inventory/audit_capture_inventory.py" "$E" "$C" > "$T/census.json"
cmp "$T/census.json" "$R/2026-11-30/capture_inventory/results.json"
.venv/bin/python -B "$R/2026-12-01/crossed_masks.py" "$K/closed_batch/decisions.json" --evidence "$E" > "$T/grid.tsv"
cmp "$T/grid.tsv" "$R/2026-12-01/results.tsv"
.venv/bin/python -B "$R/2026-12-01/bridge_integrity.py" "$K/closed_batch/decisions.json" "$E" > "$T/integrity.tsv"
cmp "$T/integrity.tsv" "$R/2026-12-01/bridge_integrity.tsv"
```

## Final verification and release checks

Completed 20 December 2026. The investigation used saved observations and explicitly staged replays. The GOAD drive was mounted. No virtual machines were started, no new Windows activity was generated and no external site was enrolled.

- The public Splunk fixture was retrieved at its pinned revision, checked by digest and replayed. The identity projection kept six candidates, the printed-time projection kept five and neither supplied an independent answer. The separate CrowdStrike comparison regenerated its saved JSON exactly. Regenerating the 54-row retained-history table also matched byte for byte.
- The independent traversal rechecked 120 graph-budget cases and 11,100 reachability queries. It confirmed 111 unchanged outcomes and nine changed outcomes after edge metadata restoration. The smaller exhaustive experiment reproduced all 60 rows excluding elapsed time, including 43 adaptive and 56 two-edge optimum matches. The learning section was checked against its saved matched evaluation. Models were not retrained.
- Crossref returned records for all 20 journal articles bearing DOIs. The remaining journal article was checked against [JMLR](https://www.jmlr.org/papers/v24/22-125.html). The conference reference was checked at [Dagstuhl](https://drops.dagstuhl.de/entities/document/10.4230/LIPIcs.ESA.2024.104). The bibliography now preserves the family names Lluch Lafuente, Bucarey L. and Ordoñez. See the [original Omega author list](https://www.sciencedirect.com/science/article/pii/S0305048324000355). The cited Microsoft protocol is the dated revision used by the study. [The revision index](https://learn.microsoft.com/en-us/openspecs/windows_protocols/ms-pkca/d0cf1763-3541-4008-a75f-a577fa5e8c5b) also lists newer revisions.
- Both LaTeX source ZIPs were extracted into clean directories. Rebuilding with the cached Tectonic bundle and three reruns reproduced the installed PDFs' extracted text exactly. Source files matched the packaged files. The logs showed no overfull boxes, unresolved citations, missing references or missing characters. The default build warned about bibliography reruns and substituted font shapes. The independent builds and rendered pages were checked. The XML listing uses ordinary margin line numbers.
- Each abstract has 236 whitespace-delimited words. The focused edition has five keywords, 11 journal articles among 16 references and no standalone proceedings citation. The full edition has six keywords, 21 journal articles among 33 references and one proceedings citation. Both use two conference-linked journal supplements. The cited years range from 2022 through 2026. Five highlights range from 70 to 79 characters.
- Each DOCX passed ZIP and XML parsing and retained the diagnostic values, editable equations and native tables. The focused file contains 28 Office Math objects and three tables. The complete file contains 314 Office Math objects, including 25 numbered displays, and 17 data tables. The LaTeX copies are seven and 23 pages. LibreOffice Writer 26.8.3 rendered the editable copies at seven and 25 pages. The page grids were inspected and neither Word preview exceeded the horizontal text check. Word desktop itself was unavailable.
- Both reviewer archives passed their checksum checks after extraction. The standalone comparison package reproduced the three new diagnostics. The selected-evidence path of the delivery-order diagnostic also passed when run from that extracted package. All 95 existing tests passed again. The case and batch sheets remain header-only.
- An unauthenticated Zenodo API metadata request independently returned version 0.2.0 and restricted access. This is a metadata check. It gives no evidence of an approved guest workflow. No archive, permission, author approval or portal submission was changed.

## Decision before submission

The external evidence gap remains. An evidence custodian must be able to distinguish certificates used once from reused certificates, verify the inventory independently of the inference table and distinguish a trustworthy association from a wrong one. If those facts are unavailable, count that batch as ineligible for a definitive joint result. See the [referee report](REFEREE_REPORT.md) for the evaluation design and release decisions.
