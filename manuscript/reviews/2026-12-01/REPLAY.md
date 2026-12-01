# Reproducing the paired omission experiment

From the extracted reviewer supplement root, run the following commands with Python 3.10 or later.

```sh
python3 manuscript/reviews/2026-12-01/crossed_masks.py manuscript/reviews/2026-11-29/capture_replay/closed_batch/decisions.json > reproduced.tsv
cmp reproduced.tsv manuscript/reviews/2026-12-01/results.tsv
```

Each row aggregates one combination of omitted CA-row count and redacted KDC-use count over six four-use batches. The possible omissions are enumerated exhaustively. Batches and underlying certificates recur across cells. For independent regeneration of the input projections, append `--evidence /path/to/public_live` with the selected evidence archive and its cryptography dependency available. A redaction removes the serial and fingerprint while retaining the issuer and authentication type.

## CA register integrity control

From the extracted supplement root, the following command replays all 24 clean and 144 transposed snapshots through the reference and SQLite implementations. It requires Python with cryptography and the versioned selected records. Each invocation checks the source certificate labels before applying the transpositions. No change is written to the evidence.

```sh
k=manuscript/reviews/2026-12-01
python3 "$k/bridge_integrity.py" manuscript/reviews/2026-11-29/capture_replay/closed_batch/decisions.json "$PUBLIC_EVIDENCE" > reproduced-integrity.tsv
cmp reproduced-integrity.tsv "$k/bridge_integrity.tsv"
```

A reviewer with only the supplement can run `python3 manuscript/reviews/2026-12-01/check_bridge_integrity.py`. This independently constructs the altered candidate sets by exchanging the two issuance indices in the recorded complete-evidence projection and redacting the selected use. It compares all nine aggregate rows with the record-level replay.
