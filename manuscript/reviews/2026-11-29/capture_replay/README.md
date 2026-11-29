# Replay of incomplete certificate evidence

The replay uses 24 previously verified certificate cases from six batches in one Windows transfer forest. The three methods receive the same records under each of seven evidence conditions. Public certificate signatures and bytes are checked offline and used to score the predicted links. The masks deliberately remove observations to measure sensitivity.

| Evidence in the replay | CertGraph and guarded SQL correct | Strong SQL correct | True issuance retained by CertGraph / strong SQL |
| --- | ---: | ---: | ---: |
| Full selected evidence | 24 | 24 | 24 / 24 |
| One CA row missing per batch | 0 | 18 | 24 / 18 |
| All CA rows missing | 0 | 0 | 24 / 0 |
| One issuance event missing per batch | 18 | 18 | 18 / 18 |
| KDC issuer and serial | 24 | 24 | 24 / 24 |
| KDC issuer and fingerprint | 24 | 24 | 24 / 24 |
| KDC issuer only | 0 | 0 | 24 / 0 |

Each cell has 24 opportunities. There were zero wrong definite links in every condition. Backfilling the six withheld CA rows recovers 24 correct links for CertGraph and guarded SQL, and six for strong SQL. This demonstrates the coverage cost of requiring a unique compatible candidate. A complete-looking strong match was correct in all 18 cases for which the strong join issued a conclusion before backfill.

Run from the repository root with Python and `cryptography` installed. Choose an output path that does not exist.

```bash
python manuscript/scripts/replay_transfer_evidence.py \
  manuscript/release/2026-11-14/public_live /tmp/certgraph-transfer-replay.json
cmp /tmp/certgraph-transfer-replay.json \
  manuscript/reviews/2026-11-29/capture_replay/results.json
```

The protocol records the projection, held-out scoring fields, and metrics. The results include the protocol and input manifest hashes and all 504 per-method decisions, including batch membership. Cases within a batch share evidence. This is an exploratory replay on known, selected records from a single deployment. It leaves population effects, naturally occurring loss, time to backfill and investigator performance unmeasured.

## Batch and source selection checks

The six batches each contain four adjudicated uses. Under one missing CA row, each batch contributes seven candidate pairs for the reference and three for strong SQL. The reference retains one extra true link and adds three incorrect alternatives per batch. The CSV-compatible tab-separated file lists counts for every condition, batch and method. Counts of alternatives describe possible review work. The study did not measure how long a person spends reviewing them.

From the repository root, reproduce both tables as follows.

```bash
python manuscript/scripts/summarize_replay_batches.py manuscript/reviews/2026-11-29/capture_replay/results.json
python manuscript/scripts/audit_replay_exports.py manuscript/release/2026-11-14/public_live thesis_research/data/lineage_live/2026-11-10 manuscript/reviews/2026-11-29/capture_replay/results.json
```

The second command requires the original local CA export captures. It checks source hashes, joins the original export rows to the batch's audit request IDs, and replays the same conditions with the additional historical rows present wherever CA exports are available. It also checks the association between original export availability and outcome in the two current-patch matrices. Reference outputs are `replay_batches.tsv` and `export_audit.json`. The capture-replay ZIP includes the saved decisions and batch analysis. The separate original exports remain under controlled access.

A post hoc sensitivity check cycles the single missing row through all four in-batch request IDs, with all other original CA rows available. In all 24 batch/row combinations the reference and guarded SQL return seven candidate pairs, four true, and no definite link. Strong SQL returns three definite pairs, all correct. Each combination reuses the four cases from its batch.
