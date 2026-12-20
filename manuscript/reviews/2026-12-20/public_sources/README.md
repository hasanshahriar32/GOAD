# Public evidence and original issuance fields

20 December 2026 · Supplement to both CertGraph manuscripts

## What changed

The earlier 504-decision comparison used a reduced representation of event 4887. It retained the request number but omitted SerialNumber. The original XML has a usable serial in 48 of 72 issuances, including every transfer case. All 48 agreed with the CA inventory. Replaying the same certificates with that field restored changes the main conclusion about export loss. Investigators should first establish what was present on the source host, which fields survived collection and how the host maps to an issuer.

The public sources answer three different questions. The enterprise releases show which fields reach researchers. The simulated workloads test the screening logic on a different log representation. The smaller examples expose the ambiguity of an account match and allow a separate check of one published certificate association. None supplies a consecutive series with independent issuance labels. We did not pool unrelated sites, treat a blank field as a negative example or use a scenario name as a certificate label.

## External evidence

| Data inspected | Observations | Interpretation |
| --- | --- | --- |
| LANL 2017, complete Windows day 1 | 55,609,151 records, 696,025 successful 4768 records, zero 4886 or 4887 | Two 4768 schemas. Neither includes preauthentication type, certificate issuer, serial or fingerprint. Certificate use is unobservable. |
| LANL 2015, all 749 activity labels and the first MiB of authentication text | All 749 rows have four fields. All 16,687 complete authentication lines have nine. The partial trailing line was discarded. | The documented label is a time, user and two computers. It cannot identify a particular certificate. The prefix validates the format only. |
| AInception, all eight published SL300 variants | 3,436,144 log lines, 3,239,021 Security events, 58,257 tickets, all successful type 2. No certificate values, 4886 or 4887 in these streams. | Simulation. Zero eligible uses in this sample. This differs from an omitted eligibility field. |
| Splunk Security XML | Six 4886, six 4887 with no native serial and one successful type-16 ticket. Five requests match the full account, five precede use by printed time and four satisfy both. | Both guards retain six on identity alone. Strong SQL selects none. The time-aware reference retains five using exact clocks. The correct parent is unknown. |
| CrowdStrike, selected report figures | For the one issued entry shown, the first authentication matches request 10 and the second excludes it. Withheld fingerprints corroborate both decisions. | Illustrative evidence. The parent of the second use remains unknown. Request 10 comes from the issued list and database, not either illustrated 4887. |

The [LANL 2017 counts](lanl_result.json) cover the first chronological day only. Days 2–90 and network flow files were outside this screen. Account and time refer to exact released domain, user and second values. We found 505,490 groups. Of those, 78,587 contained multiple records and 1,376 contained multiple distinct nonempty reported sources. In total 269,122 of 696,025 tickets (38.7%) belonged to a nonsingleton group. An independent second count sorted the targeted records by the grouping fields and reproduced these totals. A second sensitivity check collapsed rows identical across every published field, including reporting host and the presence or absence of Source. Of the 78,587 nonsingleton groups, 76,800 held a single distinct row. After 188,700 repeated rows were collapsed, 1,787 groups still had multiple distinct rows. They contained 3,622 of 507,325 distinct rows (0.71%). The two denominators answer different questions. No Windows record number was available to distinguish repeated reporting from separate identical-looking events. The [2015 label check](lanl_labels.json) uses a different release and denominator.

The [SL300 counts](sl300_result.json) cover variants 2, 4, 5, 6, 7, 8, 9 and 10, each with two periods and three hosts (dc, ca, rootca). We used the original Windows ECS streams. We excluded the parallel labelled directories from the census. A separate test below uses all 16 labelled domain-controller streams for matching. All 58,257 ticket records were on domain controllers, with 49,422 in the benign periods and 8,835 on exercise days. No targeted host and record number repeated within a stream. Of 42,620 domain, user and UTC-second groups formed separately within each stream, 15,572 contained multiple tickets. They account for 31,209 records (53.6%). Both studies count records, which may include retries or repeated reporting. Neither percentage measures false links, distinct people, unique sign-ins or certificate prevalence. The scopes differ, so the difference between percentages has no causal interpretation.

The [account comparison](../check_public_candidates.py) uses the full requested UPN after trimming and case folding, preserving any domain. The time check is strict and assumes exact printed UTC. Neither establishes the physical parent. This diagnostic is separate from running a vendor alert. For the [published pair](../../2026-11-30/external_case/README.md), the script checks the report digest and replays a manually transcribed example. It does not infer a new label from the report's illustrations. The [Microsoft 4768 examples](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/event-4768) provided a separate parser check. The current type-2 example was excluded and the previous type-15 example had a complete triple. Documentation examples are outside the counts.

## Follow-up tests using public records

The [design and changes](PUBLIC_TEST_DESIGN.md) record the retrospective design and changes prompted by the records. The [exercise results](example_results.json) are recomputed from an [anonymous timing projection](exercise.json) of the public log and the published case transcription. The raw XML check re-extracts the projection. Timestamps are represented as integer nanoseconds from the sign-in. No absolute time, host, account or original request ID enters the distributed timing file.

### Matching released copies of a ticket

The follow-up uses every original domain-controller stream and its labelled copy in the same SL300 variant and period. The 58,257 original queries are fixed across all six rules. A copy is a second representation of an event. It adds no new authentication. Neither the activity annotation nor the host and record number determines which of the candidates to select. The latter two fields form the withheld comparison key inside each stream, restricted to the Security channel. File order never selects a record. The first 48-stream census remains unchanged.

**Coverage.** Python and a second implementation using Node.js agreed on total lines, lines rejected under strict UTF-8 JSON decoding and decodable Windows 4768 counts in each of the 16 labelled streams. Across 2,824,848 lines, the decoders rejected 426,670 in four benign-period streams. These are all kinds of log lines. They cannot be counted as missing tickets. A preliminary decoder with replacement characters accepted 81 additional lines. Both strict decoders explicitly test decoding errors and do not repair malformed records. We retained the published bytes and verified their ZIP CRCs and SHA-256 digests.

Of 49,349 decoded rows carrying Windows event ID 4768, 52 failed the Security channel check, 356 lacked a matching normalized code, 52 failed the status or type check, 40 failed the timestamp format check and one lacked a usable record key. Each exclusion is counted at the first failed test. No remaining key repeated within a stream. We retained 48,848 copies. There were 48,817 keys on both sides, 9,440 original-only keys and 31 copy-only keys. Of the shared keys, 48 differed in at least one of the fields in the six matching rules. Only 36,018 shared keys occupied the same line position. Matching by row number would therefore give a misleading answer. We cannot attribute a particular missing event to a particular malformed line.

| Domain and account plus | Same key | Different key | Tie | No candidate | Different key with no eligible counterpart |
| --- | ---: | ---: | ---: | ---: | ---: |
| Second | 24,339 | 1,774 | 24,443 | 7,701 | 1,768 |
| Second and IP | 25,003 | 1,768 | 23,779 | 7,707 | 1,762 |
| Second, IP and port | 48,769 | 8 | 0 | 9,480 | 8 |
| Millisecond | 48,770 | 11 | 0 | 9,476 | 11 |
| Millisecond and IP | 48,770 | 11 | 0 | 9,476 | 11 |
| Millisecond, IP and port | 48,769 | 8 | 0 | 9,480 | 8 |

Seconds are truncated from the reported UTC timestamp. Exact source address and port are additional keys only when requested. All query records had their required fields. In the labelled pool, 11 eligible copies lacked a usable address and 13 lacked the address or port. A tie means more than one candidate and yields no selection. The first four outcome columns sum to 58,257 for each rule. The final column is a subset of the different-key column. "Correct" and "wrong" in [the result file](ticket_results.json) refer only to agreement with the published key. These measures depend on whether that key survived intact. They cannot score the certificate used.

| Stream group | Original queries | Different keys at one second | Different keys at one millisecond | No millisecond match |
| --- | ---: | ---: | ---: | ---: |
| 12 streams without decoding failures | 33,957 | 0 | 0 | 0 |
| 4 streams with decoding failures | 24,300 | 1,774 | 11 | 9,476 |

The four streams were the benign periods of variants 7, 8, 9 and 10. Their respective second-level disagreement counts were 482, 434, 419 and 439. Their millisecond counts were 7, 1, 1 and 2. This grouping follows inspection of the files. The streams share scenario design and were neither randomly sampled nor assigned to corruption. No causal comparison or deployment-wide significance test follows.

**What the controls show.** Using the intact roster as its own lookup pool, the second-level rule had 27,048 unique agreements and 31,209 ties. All 58,257 keys agreed at millisecond resolution. Against the released copies, all 11 millisecond disagreements lacked a same-key counterpart in the eligible pool. The extra address and port reduced disagreements by three, lost one agreement and increased empty results by four. Thus the ability to reject a match and the cost of failing to match must be reported together. The experiment establishes an observable failure mode for matching records across copies. It leaves production certificate linkage unmeasured.

### Distinguishing a receipt from an issuance

The Splunk file has six receipts and six issuances, all with the same requester on one CA host. Only five host and request keys occur in both sets. We hid the keys until each candidate set was fixed, then scored membership and unique choices. All six issuances remain in the denominator. A mismatch means the two published events refer to different request numbers.

| Information used | Candidate pairs | Agreed | Disagreed | Tied |
| --- | ---: | ---: | ---: | ---: |
| Requester | 36 | 0 | 0 | 6 |
| Same requester, receipt no later than issuance | 21 | 0 | 1 | 5 |
| Latest such receipt if unique | 6 | 5 | 1 | 0 |

For issuance 2 the latest preceding receipt was for request 1, just 91.2378 milliseconds earlier. No receipt for request 2 was visible. The test checks ID consistency in the release. There is no evidence about where or why the receipt is missing. Scoring only the five matched keys would remove precisely the failure of the nearest-time rule. An independent SQLite ranking by time reproduced all five agreements and the one mismatch.

For the separate issuance-to-use question, the target account matched five requested names. For each relative error bound we allowed the printed CA minus KDC time to vary in either direction by that amount. A record is certainly earlier if the upper endpoint is strictly negative and possibly earlier if the lower endpoint is strictly negative. These are sensitivity settings, without a measured clock guarantee.

| Bound in seconds | All, certainly / possibly earlier | Matching account, certainly / possibly earlier |
| ---: | ---: | ---: |
| 0 | 5 / 5 | 4 / 4 |
| 60 | 4 / 5 | 3 / 4 |
| 300 | 4 / 5 | 3 / 4 |
| 600 | 4 / 6 | 3 / 5 |

Neither the 91 ms mismatch nor the clock analysis identifies the certificate used. For the separate CrowdStrike example we reversed the withheld identifier. With serials hidden, fingerprints yielded one match and one exclusion for the reference and both SQL methods. With fingerprints hidden the serials supported the same decisions. Both identifiers describe the same certificate. There are only two comparisons, and the second has no independently established alternative parent.

## Same-certificate comparison

The [source audit](extract_native.py) checks the selected manifest and the original Windows XML digests, verifies the certificate evidence, and matches the original Security record keys within each cohort. It emits [equality codes](native_equality.json) for issuer-scoped identifiers and separate scoring labels. These codes preserve comparisons within a cohort and have no cross-cohort meaning. Sequential comparisons use the full respective matrix. Transfer groups follow the observed capture windows. The same recorded issuer mapping and equal time bounds apply to each method. The comparison concerns identification only. Event version, Windows build, workload and collection procedure varied together.

| Original 4887 version | Issuances | Serial present and agrees | Successful uses | Correct without CA rows | Correct with CA rows |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 24 | 0 | 24 | 0 | 24 |
| 1 | 48 | 48 | 42 | 42 | 42 |

All three methods agreed. The six rejected cases contributed issuance records only. All 48 version-1 events also have a separate subject-alternative-name field. None of the 72 Attributes fields contains the requested UPN pattern used for the public example. The absence of text in one field says nothing about another field. A database snapshot can corroborate a native serial even if the two records share a source of error. The scoring procedure shares some observations with inference. The paired tests are retrospective and reuse the same 24 certificates.

| Transfer replay | Event serial omitted | Event serial retained |
| --- | ---: | ---: |
| No export, correct links per method | 0/24 | 24/24 |
| Each possible single-row omission, correct links per guard | 0/96 | 96/96 |
| Same omissions, correct strong SQL links | 72/96 | 96/96 |
| Issuance arrives first, temporary withdrawals per guard | 72/72 prior links | 0/72 prior links |
| Export arrives first, temporary withdrawals per guard | 0/72 | 0/72 |
| Two mappings swapped, one use hidden, correct / wrong / deferred per guard | 216 / 216 / 144 | 216 / 0 / 360 |

Six groups of four yield 24 single-row choices and 72 other-use trajectories. Six possible pair swaps times four choices of hidden use times six batches yield 144 scenarios and 576 decisions. With the serial retained the guards explicitly flag the 360 disagreements. Counting those as correct identifications would overstate utility. Keeping fields does not resolve which source is truthful. Correlated errors may go undetected. The inspected logs do not establish that an independent enterprise would suffer this kind of field loss. See [method-level results](native_results.json) and the separate [source versus projection check](../collection_checks.json).

## Reproduction

From the repository or extracted capture supplement root, Python 3.10 or later suffices for the shipped comparisons. The verifier recomputes the decisions, reconciles aggregate rows and checks the printed results. This step reads no remote files.

~~~sh
D=manuscript/reviews/2026-12-20/public_sources
python3 -B manuscript/reviews/2026-12-01/verify_replay.py
python3 -B -m unittest discover -s "$D" -v
~~~

For a fresh public-data run, use a private empty cache outside the checkout. The fetcher uses curl over HTTPS. Allow about 1.1 GB of downloaded files and a filesystem supporting sparse temporary files for ZIP64 member access. Only the necessary byte ranges of the SL300 archives are retrieved. The [original manifest](sl300_files.json) and [labelled member list](sl300_pairs.json) record the published archive metadata, range hashes, offsets, lengths and CRCs. Complete Zenodo ZIPs were not downloaded or hashed. Each selected stream is read to EOF for a CRC check and an uncompressed SHA-256 digest. The results include those digests. The example replays import the project's cryptography dependency. Use a Python environment with that package installed for the cache audit and the original evidence check.

~~~sh
set -eo pipefail
D=manuscript/reviews/2026-12-20/public_sources
CACHE=$(mktemp -d)
python3 -B "$D/fetch_sources.py" "$CACHE"
python3 -B "$D/audit_public.py" --cache "$CACHE" --recompute --workers 4
~~~

Omit --recompute for an input digest check, aggregate reconciliation and small example replays. The full option decompresses the Windows day, the 48 original streams and the 16 pairs and checks each result against the shipped JSON. A separate optional parser comparison uses Node.js and Python on the 16 labelled streams.

~~~sh
python3 -B "$D/check_label_parser.py" "$CACHE"
~~~

The following optional commands require the original local laboratory captures and selected evidence. Those inputs are excluded from the replay ZIP. Use the same cache for the Splunk comparison.

~~~sh
python3 -B "$D/extract_native.py" manuscript/release/2026-11-14/public_live thesis_research/data/lineage_live/2026-11-10 | cmp "$D/native_equality.json" -
python3 -B "$D/../check_collection.py" "$CACHE/splunk.xml" | cmp "$D/../collection_checks.json" -
~~~

## Sources and attribution

- M. Turcotte, A. Kent and C. Hash, “Unified Host and Network Data Set,” *Data Science for Cyber-Security*, World Scientific, pp. 1–22, 2018. [Original chapter](https://doi.org/10.1142/9781786345646_001) and [LANL 2017 data, LA-UR-17-20763](https://csr.lanl.gov/data/2017/).
- A. D. Kent, “Comprehensive, Multi-Source Cybersecurity Events,” Los Alamos National Laboratory, 2015. [Dataset DOI](https://doi.org/10.17021/1179829) and [authentication and label schemas](https://csr.lanl.gov/data/cyber1/). See also A. D. Kent, “Cybersecurity Data Sources for Dynamic Network Research,” *Dynamic Networks in Cybersecurity*, 2015.
- Both LANL releases were read from [Taqui's fixed public mirror revision](https://huggingface.co/datasets/Taqui/lanl-cyber-datasets/tree/26b44e74f7ee7fd76acd37c1bef97064a423c977). The mirror date describes distribution. The observations are older.
- The AInception Consortium, [The AInception Dataset](https://doi.org/10.5281/zenodo.17659656), Zenodo, 2025, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). We selected the named streams, counted fields and aggregated records. No raw logs are redistributed.
- Splunk, [Security fixture at commit 8c0e2c6d](https://github.com/splunk/attack_data/blob/8c0e2c6d6354626494c25c8c76c7dd9ad6d552cb/datasets/attack_techniques/T1649/certify_abuse/certify_esc1_abuse_winsecurity.log) and [published association rule](https://research.splunk.com/endpoint/f0306acf-a6ab-437a-bbc6-8628f8d5c97e/).
- CrowdStrike, [Investigating Active Directory Certificate Services Abuse](https://www.crowdstrike.com/wp-content/uploads/2023/12/investigating-active-directory-certificate-abuse.pdf), 2023, Figs. 4, 5, 10, 21 and 23.
