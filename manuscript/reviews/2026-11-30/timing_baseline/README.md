# Latest-prior issuance comparison

This retrospective comparator asks whether the collection schedule alone can recover the physical issuance. Pool selected CA issuance events and successful certificate KDC authentications separately in each of the five workloads. Deduplicate by computer and event record number. Rank by printed UTC time, retaining ties and allowing issuance at the use timestamp. A unique most recent prior issuance is the prediction. If several tie at the latest time, or there is no prior issuance, defer. Eligible uses include all 66 successful certificate authentications. All 72 captured issuance records can compete, including those associated with the six rejections.

The released projection preserves the relative ordering of timestamps within each cohort. Equal integers represent tied times. It omits timestamps, record numbers, account names, certificate material and duration. The index into the issuance list identifies the candidate. The parents list is a scoring key in use-list order. Predictions use the two event-order lists. To reproduce the counts from the supplement alone, run the following from this directory.

```sh
python score.py > reproduced.tsv
cmp reproduced.tsv results.tsv
```

To reconstruct the projection from the restricted selected evidence, install the same Python cryptography dependency as for the existing certificate verifier. Supply the authorized public_live directory to the following commands. The extractor first checks the 72 certificate cases against the evidence manifest and verifier. It processes printed timestamps at full fractional precision. Within each cohort it maps the public leaf to CA evidence by serial and fingerprint, to the issuance by request number, and to a successful KDC record by certificate issuer, serial and fingerprint. These joins provide the answer key. Each of the five cohorts uses one CA namespace.

```sh
python extract.py /path/to/public_live > reproduced.json
cmp reproduced.json order.json
```

All four sequential matrices delivered correct top-ranked parent issuances across their 42 successful uses. Twelve of these use separate CA and KDC hosts. Thirty use one host. The same-host transfer cohort yielded six correct and 18 wrong top-ranked issues. Each of its six batches contained four issuance records followed by four successful uses. Among the four uses, the actual parent occupied each prior-issuance rank once. Differences across existing workloads also include configuration, scheduling and recording conditions. The analysis cannot identify an isolated causal effect of concurrency or an operational error rate. Relative recorded order does not establish the physical order of operations across hosts.
