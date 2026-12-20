# CertGraph capture replay

**Which evidence was available?** The released case projection omitted the serial from every issuance. All 24 original transfer events included a serial. With that field and the issuer mapping, all three methods recovered the 24 links even without database rows. The offline verifier checks both views. Read manuscript/reviews/2026-12-20/public_sources/README.md for the paired comparison, the two LANL releases, AInception and the two worked examples.

The original reduced replay compares three methods for linking an authentication to a certificate issuance. It uses 24 previously outcome-checked certificate uses, grouped into six batches from one Windows forest. Each method receives the same inputs in each of seven conditions. The conditions represent deliberate omissions from recorded evidence. The full replay yields 504 decisions.

When the event serial and one CA export row per batch are withheld, CertGraph and guarded SQL retain all 24 true issuances among the candidates and defer all 24 definite links. The strong SQL join resolves 18 correctly and defers six. With the full selected evidence, all three methods resolve all 24 links. The decision rows preserve the batch structure, alternative candidates and published scoring labels.

The public follow-up tests treat three units separately. AInception tests whether a ticket record can be identified across released copies. Splunk supplies five shared request keys for six issuances and an unlabelled sign-in. The CrowdStrike report supports checking a specific certificate against two sign-ins. See the design, decoder rules and measured denominators in manuscript/reviews/2026-12-20/public_sources. The offline check uses the shipped summaries for large datasets. The --recompute option in that directory's README runs the large public inputs again.

## Reproduce the principal comparisons offline

From the extracted supplement root, run the following with Python 3.10 or later.

```sh
python3 manuscript/reviews/2026-12-01/verify_replay.py
```

The command checks batch counts, closed assignments, per-use elimination, timestamp ordering, two-sided identifier omissions and the CA transposition controls. It uses the included deidentified projections and saved decisions. The [record-level replay instructions](manuscript/reviews/2026-12-01/REPLAY.md) describe independent regeneration from the selected certificate evidence.

## Input files

The saved decisions in `manuscript/reviews/2026-11-29/capture_replay/results.json` and the included batch analysis can be read and checked without access to the Windows evidence archive.

Recomputing the case-level predictions and certificate labels requires the complete selected evidence directory named public_live. A copy is tracked in the study repository at manuscript/release/2026-11-14/public_live in revision ca21896. The separately deposited Zenodo archive restricts its files. The selected evidence includes public certificates, signed requests and laboratory event fields. The supplement contains no original Windows capture files.

With authorized access to archive version 0.2.0, locate `original/CertGraph_Artifact_v0.1.0.zip` inside it. Extract only the `public_live/` subtree from that inner archive to a separate directory. Version 0.1.0 also contains the same subtree directly. Its complete 72-case index is necessary because the evidence verifier checks all released cases before the 24 transfer cases are scored. The expected SHA-256 digest of `public_live/MANIFEST.json` is `b3ab9c2b6e47bddc6f62e0cd439661877d4cfceeefb96a750ed7fa7e6c009cce`.

## Check the batch results with the included files

Run from the extracted supplement root. The script uses the Python standard library and checks the paired predictions, reported outcome totals and compatible candidate sets. It writes one row per batch, evidence condition and method. The candidate-pair counts describe the number of possible links in the output. Human review time was not measured.

```sh
python manuscript/scripts/summarize_replay_batches.py manuscript/reviews/2026-11-29/capture_replay/results.json > reproduced-batches.tsv
cmp reproduced-batches.tsv manuscript/reviews/2026-11-29/capture_replay/replay_batches.tsv
```

## Reproduce the predictions

Run the following commands from the extracted supplement root using Python with SQLite support and the `cryptography` package. This supplement was tested with Python 3.11.17, SQLite 3.53.1 and cryptography 49.0.0 during packaging. Set `evidence_dir` to your authorized extracted input directory. The output filename must be new.

```sh
sha256sum -c SHA256SUMS
evidence_dir=/path/to/public_live
python manuscript/scripts/replay_transfer_evidence.py "$evidence_dir" reproduced.json
cmp reproduced.json manuscript/reviews/2026-11-29/capture_replay/results.json
```

The replay pools records within batch, deduplicates audit events and checks the input manifest. All three methods see identity fields under equal time intervals. The original release used leaf certificates to select CA rows. The extra audit checks the same comparisons against the unfiltered original CA exports. The detector receives identity fields, and the scorer uses the leaf certificates. The saved protocol records the evidence assumptions, mask definitions and denominators. A byte-identical rerun verifies reproducibility of these selected records. Measurements of enterprise loss rates, observer performance and elapsed backfill time require additional evidence.

The source code carries the existing GPL-3.0-only terms in `LICENSE`.

## Additional local check using original CA exports

The saved export audit reports how many rows were present in each original table and the result of replaying all 504 decisions. To rerun it with separately authorized original captures, supply the selected evidence directory, the root containing the per-case CA export captures, and the saved decision file.

```bash
python manuscript/scripts/audit_replay_exports.py /path/to/public_live /path/to/original/captures manuscript/reviews/2026-11-29/capture_replay/results.json
```

The script checks the original file hashes against the selected evidence provenance. Its expected aggregate output is in `manuscript/reviews/2026-11-29/capture_replay/export_audit.json`. The original local CA tables are outside this supplement and the versioned artifact.

The source check also cycles the single missing row through all four request IDs in each batch and reports the counts for each choice.

## Joint assignments, an external fixture and independent validation

The closed_batch directory adds a retrospective analysis of all 96 export masks on the same six Windows batches. Its two counterfactual controls separately violate distinct use and complete capture. Reviewers can verify every saved mask and control with Python's standard library from the root of this supplement.

```sh
python manuscript/reviews/2026-11-29/capture_replay/closed_batch/check.py
```

The external_data_screen directory documents a pinned third-party Windows fixture, the available fields and its missing scoring label. Run its check_splunk_fixture.py with the same dependencies as the main replay. An optional path supplies the input offline. Without a path it retrieves the public fixture and checks its digest.

The independent_validation directory contains an empty external-case roster, a stage-blinded protocol and a tested scoring script. Its test data are fictional. Run its tests with the following command.

```sh
python -m unittest discover -s manuscript/reviews/2026-11-29/independent_validation -p 'test_*.py'
```

## Retained issuance history

The retrospective sensitivity analysis evaluates the four current uses against all issuances from the current and preceding transfer batches. The comparison adds actual issuance events from the same CA, alongside the corresponding export rows. Three matched masks keep the full export, remove only the lowest-numbered current row, or retain that omission in every earlier batch. No later issuance or authentication enters an earlier snapshot. The timestamps are projected to one common time cell. The growing pool covers these recorded batches only. All 54 aggregate rows derive from the same 24 verified uses. From the extracted supplement root, the following commands reproduce the TSV given the selected evidence directory.

```sh
python manuscript/scripts/replay_retained_issuances.py "$evidence_dir" > retained.tsv
cmp retained.tsv manuscript/reviews/2026-11-29/capture_replay/retained_issuances.tsv
```

The timing_baseline directory under manuscript/reviews/2026-11-30 supplies the deidentified cohort-local event ordering, a standard-library scorer and results for all 66 successful uses. The closed_batch directory includes a per-use elimination comparator over the same saved candidates. Both analyses can be reproduced from this supplement without the selected records. Each directory has its commands and assumptions in README.md.

The external_case directory under manuscript/reviews/2026-11-30 includes a manually verified transcription of selected public CA and KDC fields from a CrowdStrike investigation example, a per-use replay and saved results. The fingerprint is reserved for checking the pairings. Run replay.py there and compare the output to results.json. Only the transcribed fields are required.

The [Security capture census](manuscript/reviews/2026-11-30/capture_inventory/README.md) reconciles 1,436 original event 4768 records with the selected fields and the 66 evaluated successful certificate uses. The supplement includes the cohort counts, audit code and eight tests. Running the census on study records requires the retained Security exports and selected evidence.

## Additional checks in manuscript/reviews/2026-12-19

The main verification command also compares three results against the included JSON outputs.

- `forced_links.py` enumerates every labelled four-by-four graph. It first checks feasibility by permutation, then compares forced edges with repeated row and column elimination. It also checks the crossed masks, transpositions and a five-by-five counterexample.
- `delivery_order.py` drives the reference update method and two SQLite comparators with anonymous equality patterns from the complete strong-identifier projection. Its order of delivery is constructed. Run it again with `--evidence /path/to/public_live` to use the selected certificate evidence. Both paths should produce the same JSON. The latter requires the cryptography package.
- `direct_match.py` compares accepting direct matches and keeping unresolved alternatives with the guard and strong join. Its inputs include the saved synthetic predictions for 432 histories and their checksum. Only the predictions file of that synthetic experiment is bundled. This check rescores the saved outputs and uses no new cases.

## Independent study tools and collection checks

The new check_joint.py test compares the field batch scorer to 192 saved laboratory projections, including reuse and missing-parent controls. The inputs are the earlier four-use candidate sets. No site judgments were collected. The three premise values for this software check are test settings.

The separate collection_checks.json reports a source-versus-release projection check and a retrospective inventory search. Of 66 successful uses, 48 matched their own original CA export, six more matched another original trial export in the same cohort, and 12 had no match in that cohort's original exports. These are laboratory observations. A later snapshot supplied the 18 missing own-trial mappings for verification. The exports give no proof of initial analyst availability.

Recomputing check_collection.py requires the GOAD repository with its original captures in thesis_research/data/lineage_live/2026-11-10 and its selected records in manuscript/release/2026-11-14/public_live. Pass the local copy of the pinned Splunk Security XML described in external_data_screen/SCREEN.md as its only argument. The data are not embedded in this supplement. The field packet is empty and may be tested offline without the original records.

## Enrollment receipts, original windows and repeated use

The [receipt checks](manuscript/reviews/2026-12-20/receipt_check/README.md) reconstruct the 66 successful request labels from scoped client and certificate codes. The one-command replay verifies the four conditions on 54 original capture windows, the separate one-certificate pilot, the same-request file exchanges and the indistinguishable repeat histories. Inspecting source records requires the original capture tree. For the additional regression tests run the following command.

~~~sh
python3 -B -m unittest discover -s manuscript/reviews/2026-12-20/receipt_check -q
~~~
