# Which request supplied the certificate?

20 December 2026 · Follow-up to the [source screen](../public_sources/README.md). The [design notes](PROTOCOL.md) distinguish the retrospective questions from two further checks added after inspecting the files. All results here come from saved, controlled Windows workloads.

## Decision for the manuscript

All three methods linked the 66 successful uses from 54 original capture windows without a later CA snapshot. Client receipts supplied a second reconstruction of the labels. A separate collection pilot recorded repeated use of one certificate. When a ticket loses its certificate identifiers, a unique assignment can still be wrong despite complete issuance coverage and accurate records.

This supports a controlled study of the evidence needed for attribution. The results cannot demonstrate superior accuracy over SQL, independently adjudicated production performance, analyst time saved or the frequency of reuse. A stronger test would include consecutive eligible authentications at an independently managed site, the issuance history accessible at first review and a separately retained transaction record binding the request number to the returned certificate. Retain all unknown labels, missing counterparts and repeat uses in the denominator.

## 1. Rebuilding the scoring key

All 72 enrollment transcripts printed the request number twice, once quoted and once unquoted. These copies must agree and constitute one observation. Each number appeared in events 4886 and 4887 within its cohort. The transcript and returned public certificate are associated by the trial directory and manifest. The saved request and certificate match the public DER files byte for byte after decoding. We verified each recorded RSA request signature and compared its public key with the returned certificate. Twelve requests used the legacy SHA-1 signature algorithm and 60 used SHA-256.

The scoring join matches the held-out KDC fingerprint to the saved leaf within the issuer and cohort. It requires neither serial nor any CA database row. The earlier CA-derived key is opened only for the final comparison. The predictors receive the issuer, issuance request number, available event serial, ticket serial and successful certificate preauthentication. With times equal they receive no receipt text, leaf bytes, trial names, target accounts, fingerprints or earlier answers. We used all issuances in each cohort, including the 24 transfer issuances together.

All 66 successful labels agreed with the earlier reconstruction. The six other issuances remain in the inventory. The paper addresses rejection evidence separately. The reference, guarded SQL and strong join each linked 42 successes and deferred 24.

The [Microsoft client documentation](https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/certreq_1) describes the CA returning a request identifier to its caller. This explains why the client and CA database can share a common error. Unkeyed digests check for changes since the recorded manifests. They cannot establish capture time, source authenticity or that the correct file was initially stored beside each receipt. Both reconstructions share the case roster, CA, issuer mapping and KDC event.

### Can a signed request identify the returned certificate?

| Within each cohort | Distinct DER requests | Distinct public keys | Enrollments sharing a request |
| --- | ---: | ---: | ---: |
| Each of four sequential matrices | 6 | 6 | 9 of 12 |
| Transfer | 4 | 2 | 24 of 24 |
| Sum of within-cohort counts | 28 | 26 | 60 of 72 |

For every unordered pair with identical signed request bytes we exchanged the returned leaf associations in memory. All 96 exchanges preserved the signature and key checks. In 90 cases two successful labels changed and in six cases one changed. The event serial exposed all 78 version-1 exchanges. All 18 version-0 exchanges lacked that check. These controls deliberately violate the file digests. They test what the request alone establishes. They are separate from the 144 swaps of CA database mappings.

## 2. Did later records supply the answer?

[windows.py](windows.py) opens original XML and the same trial's original export if present. It uses the pinned release for the roster and manifest digests. It reads no client files, supplemental exports or earlier labels. Copies of the same XML in a cohort must have the same export digest. A request observed in the window is required before a database row can enrich an issuance. We withhold ticket and database fingerprints. Sorted event positions within each cohort align predictions and receipt labels.

All three methods produced these counts on the same 54 windows. The 48 sequential windows have one issuance each. The six concurrent windows have four each. Six sequential windows have no successful certificate use.

| Issuance serial source | Correct | Wrong | Deferred |
| --- | ---: | ---: | ---: |
| Neither | 0 | 0 | 66 |
| Native event | 42 | 0 | 24 |
| Original export where captured | 48 | 0 | 18 |
| Both where captured | 66 | 0 | 0 |

The per-use intersection is 24. The event alone supported 18 additional uses without a contemporaneous export. The original export alone supported 24 without an event serial. The later snapshot used to corroborate 18 outcomes contributed no prediction input. This checks finished windows. It cannot tell us when a decision first became possible. One issuance is an easy candidate pool. The control with neither serial shows that the methods still defer on a weak singleton.

## 3. Reuse and the limit of assignment

One seed certificate was used 48 times on the restored transfer infrastructure, eight times in each of three idle and three polling runs. We excluded the two sign-ins in the seed window. The seed receipt, KDC fingerprints and ticket serials identify the same certificate across all six measured runs. The initial 27-row inventory and all 33 poll exports agree on request, serial and certificate hash. None of the six measured windows contains a fresh issuance.

Each polling run captured seven of eight successful workload events before verification, or 21 of 24 in total. The later reads contained all 48 measured uses across both arms. Retaining the seed issuance let all three methods link all 48, with or without the export. With only the database and tickets they all deferred. The database still identified a request. The evaluated methods require an issuance event as the parent. This is a modeling choice and a retention check with one certificate. The pilot had complete ticket identifiers. Its events are separate from the redactions below.

For each original transfer batch, hide one ticket identity in turn and keep all native issuance serials. The three visible certificates determine their three issuances. Under the one-use assumption the fourth issuance is forced. Alternatively, replace the hidden certificate with any visible identity **before** redacting it. All retained fields stay the same and the correct fourth answer changes. No deterministic decision on those fields can be correct for every compatible history. A unique assignment is insufficient evidence of distinctness.

| Rule | Original histories, correct / wrong / deferred | Repeat alternatives, correct / wrong / deferred |
| --- | ---: | ---: |
| Reference, guarded SQL or strong SQL, each | 72 / 0 / 24 | 216 / 0 / 72 |
| Assume one use per certificate | 96 / 0 / 0 | 216 / 72 / 0 |
| Joint rule alone when distinctness is unknown | 0 / 0 / 96 | 0 / 0 / 288 |

There are only 24 distinct visible inputs. We score each decision vector against one original and three alternative histories. The field kit withholds the joint decision when a premise is unverified. The individual rule still retains the three direct links. The alternatives have no assigned probabilities. Neither experiment measures a production error rate.

## Reproduce

From the repository root or extracted supplement, run with Python 3.10 or newer.

~~~sh
set -o pipefail
D=manuscript/reviews/2026-12-20/receipt_check
python3 -B "$D/replay.py" | cmp "$D/results.json" -
python3 -B -m unittest discover -s "$D" -q
~~~

The portable inputs [equality.json](equality.json) and [windows.json](windows.json) contain scoped equality codes and counts. They omit transcripts, original certificate identifiers, event keys, identities and timestamps. Each cohort, pilot and original window uses a separate codebook. The [results](results.json) are recomputed with the reference engine, both SQL strategies and the field kit's assignment rule. The earlier CA-derived labels are in the adjacent public_sources folder.

Re-extraction requires authorized local access to the retained captures, the public release and an environment with cryptography installed. These additional commands check the derivation of the portable inputs from the original records.

~~~sh
set -o pipefail
D=manuscript/reviews/2026-12-20/receipt_check
P=manuscript/release/2026-11-14/public_live
B=thesis_research/data/lineage_live/2026-11-10
.venv/bin/python -B "$D/extract.py" "$P" "$B" | cmp "$D/equality.json" -
python3 -B "$D/windows.py" "$P" "$B" | cmp "$D/windows.json" -
~~~
