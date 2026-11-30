# Retrospective Security capture census

The 72 case paths contain 54 distinct Security XML exports. Across 9,324 unique records in those exports, 1,436 are event 4768. Of these, 66 report a successful certificate-based ticket request. Each matches a different public case. All 1,436 original event 4768 rows appear with the same timestamp and selected field values in the corresponding public case windows.

| Cohort | Case paths | Distinct exports | Captured 4768 | Successful certificate matches | Successful type 2, no certificate fields | Failed without certificate fields |
|---|---:|---:|---:|---:|---:|---:|
| Paired policy | 12 | 12 | 240 | 12 | 228 | 0 |
| Independent 2019 | 12 | 12 | 192 | 12 | 180 | 0 |
| Current-patch UPN | 12 | 12 | 384 | 6 | 372 | 6 |
| Current-patch SID | 12 | 12 | 384 | 12 | 372 | 0 |
| Transfer workload | 24 | 6 | 236 | 24 | 212 | 0 |
| Total | 72 | 54 | 1,436 | 66 | 1,364 | 6 |

The 66 matches comprise 13 administrative and 53 self uses. There were zero unrepresented certificate-bearing successes within the retained windows. The six unsuccessful 4768 records have status 0x42, missing preauthentication type and no certificate identifiers. Security records alone cannot attribute these six events to individual certificates. No event 4771 appeared in the examined XML. The event-ID histogram includes 2,981 event 4624 records, 216 event 4648 records and 212 event 4769 records. These are counts of other recorded events, and each measures a different operation.

## Method

1. Use the case roster named in the public evidence manifest. Verify the roster and every case evidence file with the release SHA-256 entries. Verify each original capture manifest with the digest in the public case evidence. Require the source XML digest to match independently stored entries in the original capture manifest and the released evidence. These hashes verify consistency with the recorded files. They do not establish origin or completeness of log acquisition.
2. Count source documents by SHA-256 within cohort. The transfer case paths share six batch exports. Count events by cohort, source computer, channel and event record ID. Fail on reuse of that key with a different timestamp, event ID, field values or serialized XML event body. Cohort scoping allows separate snapshot histories. Compare each release window against its corresponding raw export, including all selected fields of each event 4768. Rows that differ in any window count as discrepancies even when another case retained the correct fields.
3. Before consulting case labels, classify each distinct Security 4768 by status, preauthentication type and certificate-field presence. A success has numeric status zero. The study's certificate preauthentication set is 15, 16 and 17. Count a successful record toward the candidate denominator if it has a type in this set or any populated certificate field. Report type-matched events with incomplete identities and certificate-bearing events with other preauthentication types separately. In these captures every candidate had type 16 and a complete issuer, serial and SHA-1 certificate thumbprint. All other successful 4768s had type 2 and no certificate fields.
4. Look up the issuer, serial and thumbprint in the cohort's released CA rows. Require one owner and the raw row's timestamp, full released field projection and record key in that owner's window. Match the recorded target domain, account name and SID to that case's administrative or enroller identity and reported outcome. Count unmatched candidates and successful public cases without a source match separately. The public artifact's certificate verifier independently tests the published CA/certificate bindings.

The estimand is the represented share of successful certificate-bearing event 4768 records within the supplied exports for the published roster. The study selected these cohorts, capture windows and event types. It supplies neither a census of every event on each host nor independent estimates of operational recall, false positives, prevalence, or performance on new environments. Counts of other events in these windows do not constitute benign labels. No event, host, account, ticket or certificate identifiers appear in the aggregate output.

## Reproduce

Python 3.9 or newer with its standard library is sufficient. The first input is the released public evidence directory containing MANIFEST.json and cases.json. The second input is the local original capture directory containing the cohort directories. For the original study these are manuscript/release/2026-11-14/public_live and thesis_research/data/lineage_live/2026-11-10. The raw input is restricted to each rostered case's manifest.json and events.xml. A public-only installation can inspect the aggregate and run the synthetic regression suite. Recomputing the source census requires the original Security exports.

```bash
python3 audit_capture_inventory.py "$PUBLIC_EVIDENCE" "$ORIGINAL_CAPTURE_ROOT" > reproduced.json
cmp reproduced.json results.json
python3 -B -m unittest discover -p test_capture_inventory.py -v
```

Results are stratified by cohort. The JSON also records every observed event ID and the combinations of status and preauthentication type observed for event 4768.
