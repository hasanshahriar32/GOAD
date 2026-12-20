# Public-data screen and reproducibility log

20 December 2026 · The target is a **series of independently adjudicated issuance-to-use links** with a sampling denominator. No eligible series was located in the sources below. The search was purposive and cannot rule out all other collections. No new participant data were obtained.

## Completed public-data analysis

The [source audit and reproduction guide](public_sources/README.md) supersedes the preliminary catalog screen. We read the complete first Windows day of LANL 2017, the separate 2015 label file and an authentication sample, all 48 selected AInception SL300 streams, the Splunk exercise and the published CrowdStrike case. We reproduced both examples. The public sources establish observable fields, ambiguity and one externally corroborated match and exclusion. They leave production link accuracy unmeasured.

**Correction to the original replay.** The selected GOAD records drop 48 serials present on the original 4887 events. All 48 serials agree with the corresponding CA rows. With known issuer scope and no order filtering, each method resolved the 42 version-1 successes without any export. None resolved the 24 version-0 successes under that condition. In the paired transfer test retaining the serial changed 72 withdrawals to zero. The 504 earlier decisions and older delivery-order results describe the reduced projection only. The original event check and [paired results](public_sources/native_results.json) use the same cases. We do not count them a second time.

**Implication for journal review.** The strongest new result concerns evidence preservation. A controlled collection choice erased a field that made the more elaborate inference unnecessary on the intact transfer workload. The cases provide no evidence that the reference outperforms either SQL implementation on intact inputs. A field study should measure loss of the native serial and first-review availability of the issuer mapping before comparing downstream methods. A consecutive public series with independent parent labels would also qualify.

## Which sources can be used?

| Source and inspection | What it contributes | What it cannot establish |
| --- | --- | --- |
| [LANL Unified Host and Network](https://csr.lanl.gov/data/2017/) · full WLS day 1 and field dictionary | 696,025 tickets among 55,609,151 rows. Of those tickets, 269,122 share domain, account and second with at least one other. | No listed 4887 or certificate serial/fingerprint fields in this release. Its ticket volume cannot stand in for certificate sign-ins. |
| [LANL multi-source events](https://csr.lanl.gov/data/cyber1/) · parsed the full 749-row activity label file and 16,687 complete authentication rows from the first MiB | The four label fields and nine observed authentication fields match the documented schemas. | The labels concern activity and lack the specific CA request and certificate selection needed for this task. |
| [AInception](https://zenodo.org/records/17659656) · eight SL300 variants, 48 files | All 58,257 ticket events reported type 2. Of these, 31,209 shared domain, account and second within a stream. | Simulated logs. No 4886, 4887 or successful certificate signal in the selected streams. |
| [Splunk Security fixture](https://github.com/splunk/attack_data/blob/8c0e2c6d6354626494c25c8c76c7dd9ad6d552cb/datasets/attack_techniques/T1649/certify_abuse/certify_esc1_abuse_winsecurity.log) · downloaded, verified and parsed | Six requests, six issuances, one successful type-16 event with complete issuer, serial and fingerprint. The site screener recovered all 13 unique events. | Publisher-controlled exercise with no independent parent label. Six candidate issuances using identity alone. The [earlier review](../2026-11-29/external_data_screen/SCREEN.md) also checks companion files. |
| [CrowdStrike worked investigation](https://www.crowdstrike.com/wp-content/uploads/2023/12/investigating-active-directory-certificate-abuse.pdf) · repository's [reproduction](../2026-11-30/external_case/README.md) | A published request and two displayed authentications allow one corroborated match and one exclusion. | Selected illustrations do not supply the second use's parent or a consecutive sample. |
| [Microsoft 4768 examples](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/event-4768) · parsed the current and previous XML examples after removing display bullets | The reader separates a type-2 ticket from the earlier type-15 example with all three fields. Useful as a formatting check across event versions. | No corresponding CA inventory, population or physical key. |
| [Microsoft CA audit list](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/audit-certification-services) and [Citrix FAS documentation](https://docs.citrix.com/us/en/federated-authentication-service/current-release/config-manage/security.html) · workflow design | Defines issued versus received records and an example workflow in which later sessions can use an existing certificate. | Documentation cannot establish any partner's actual configuration, retained fields or missingness. |

The search covered Windows certificate issuance, PKINIT, events 4768 and 4887 together, anonymized enterprise collections, Zenodo and Hugging Face datasets, smart-card sign-in logs, and public Windows audit samples. A separate comparison of public repository **file names** used the following recursive Git tree revisions. A name search cannot rule out usable events in unlabelled files.

| Catalog at returned revision | Files | Paths matching discovery terms |
| --- | ---: | ---: |
| [Splunk](https://github.com/splunk/attack_data/tree/5950536c6392deaf5332da997ce41c48f4ac4e05) | 4,405 | 33 |
| [Yamato Security](https://github.com/Yamato-Security/hayabusa-sample-evtx/tree/0845333ecb4afcf64c55c6e10946383f168f308c) | 603 | 5 |
| [OTRF](https://github.com/OTRF/Security-Datasets/tree/d9d40ef123d2c87d5d3df28c96bcab4f0faccc87) | 733 | 0 |
| [EVTX samples](https://github.com/sbousseaden/EVTX-ATTACK-SAMPLES/tree/4ceed2f4706daf601c212a8f91c113dd85349a2c) | 316 | 0 |

All four recursive trees reported complete responses. Candidate terms included 4887, 4768, AD CS, certificate, certification, PKINIT, T1649, smart card and Certipy, case insensitive, excluding common executable and source-code extensions. An additional EVTX-ETW-Resources tree request failed and is excluded. Counts refer to matching paths and include related metadata and unrelated material. Of these four catalog searches, only the Splunk fixture contributed to the event counts. LANL and AInception were obtained separately. Never combine unrelated sites or exercises by request number.

## New laboratory result

The [counter](check_collection.py) verified each selected evidence file and raw Security and original CA export file against its recorded digest. It grouped files within the five named cohorts, collapsed identical XML files by digest, and deduplicated the three targeted event types by original host, Security channel and record number. The comparison used the actual selected release as the second view. **That view is a curated projection. No production forwarding system was measured.**

| Original cohort | Successful uses | Association in own export | Found only in another original trial export within cohort | Absent from all original exports in cohort |
| --- | ---: | ---: | ---: | ---: |
| Paired policy | 12 | 12 | 0 | 0 |
| Separate Server 2019 | 12 | 12 | 0 | 0 |
| Updated UPN | 6 | 0 | 6 | 0 |
| Updated SID | 12 | 0 | 0 | 12 |
| Transfer | 24 | 24 | 0 | 0 |
| **Total** | **66** | **48** | **6** | **12** |

The search compared final request number, normalized serial and fingerprint within each cohort. It used final verification data to count retrospective recoverability. No matching information was used to claim earlier arrival. In particular, the updated SID cohort had no original trial CA export to search. Absence from those files says nothing about whether a certificate existed in the live CA database. The separate supplement used for verification supplied all 18 missing trial rows. These facts refine the [earlier audit](../2026-12-19/EVIDENCE_AUDIT.md) and now appear in both manuscripts.

The 54 distinct original XML exports contain 1,436 ticket events, 72 request receipts and 72 issuances. All 66 successful certificate signals retain their identifiers in the release. All 72 issuance events retain their request number. The selected view has zero issuance serials, down from 48 on the original records. The release omits the 72 receipt events. The case-level projection repeats 780 targeted observations across files, which the screen collapsed. See [machine-readable results](collection_checks.json).

## Software checks

The [joint comparison](check_joint.py) used the saved guarded domains in 96 masks, 72 reuse controls and 24 missing-parent controls. Its choices matched all 768 saved use-level decisions. Its feasible candidate sets matched all 480 uses in feasible groups. All 72 reuse groups were infeasible. The site scorer preserves local candidates on deferral while the original infeasible assignment has empty joint sets. Setting one premise to unknown or no withheld every joint decision in separate runs. These settings test software and do not represent human judgments. See [counts](joint_checks.json).

From the GOAD root, use a local copy of the pinned public XML named above. The exact file SHA-256 is eff127ee1bff7e55f2413f4a344bb28121f560720a694e73f54450285586f15f. The [prior fixture script](../2026-11-29/external_data_screen/check_splunk_fixture.py) specifies its download URL. The collection script requires the existing laboratory tree. The joint script uses only the shipped replay decisions.

~~~sh
D=manuscript/reviews/2026-12-20
K=manuscript/reviews/2026-11-29/independent_validation
python3 -B "$D/check_collection.py" /private/pinned-splunk.xml | diff -u "$D/collection_checks.json" -
python3 -B "$D/check_joint.py" | diff -u "$D/joint_checks.json" -
python3 -B -m unittest discover -s "$K" -v
python3 -B manuscript/reviews/2026-12-01/verify_replay.py
~~~

The [field study plan](FIELD_STUDY_PLAN.md) separates the pilot, operational endpoints, physical key and tests of external validity. No site results are included in the submission.

## Release verification

The revised run passed 78 project tests, 18 independent-validation tests, eight inventory tests and five public-source tests. Both newly extracted ZIPs passed their SHA-256 manifests and the 18 kit tests. The extracted reviewer replay reproduced the local output. Its five public-source tests and cached input audit also passed. The standalone site screen reproduced the pinned fixture counts. A prior check used simulated additions to the six intake files to confirm that both builders rejected populated forms. Keep private work outside the distribution tree.

The focused and complete editions occupy eight and 24 LaTeX pages. The editable documents contain 28 and 314 native equations, respectively. Their LibreOffice previews occupy eight and 26 pages. Microsoft Word desktop pagination remains unverified. The LaTeX builds had no unresolved citations or references, overfull boxes or missing characters. The original XML listing line numbers occupy the complete article's left margin on page 3.

## Follow-up question — Can a public dataset replace a partner?

Yes for an evaluation of evidence sufficiency, abstention and controlled sensitivity. Field accuracy requires a trustworthy answer key for a defined sample, and natural prevalence requires a denominator reflecting the target population. Both could come from a suitable public release. No direct collaboration is logically required. Neither condition was met by a public series in this search. The [AInception SL300 screen](public_sources/sl300_result.json) now covers both periods and the three relevant Windows hosts in each published variant.

**New public-only check.** The [published Splunk detection](https://research.splunk.com/endpoint/f0306acf-a6ab-437a-bbc6-8628f8d5c97e/) associates issuance and authentication records by user. This raises a narrower question. How many distinct issuance records in the pinned sample would remain if a reviewer used a full account-name comparison, optionally requiring issuance before use?

| Conditions on the six distinct 4887 requests | Remaining |
| --- | ---: |
| No filtering | 6 |
| Issued before the successful 4768 by printed clock | 5 |
| Requested user principal name matches the target account | 5 |
| Both filters | 4 |

The [script](check_public_candidates.py) checks the digest, counts distinct source and request number pairs, extracts full requested user principal names, trims surrounding spaces, folds case and compares the whole string to the target account. It does not remove the domain. The time filter uses strict order on recorded UTC values. The log gives no clock-error bound. This is a diagnostic on a fixed sample, separate from executing the vendor's full detection query. A missing or different requested name cannot in general exclude the physical parent. Even the four remaining records are only account-and-time matches. Correctness and true-parent retention are unknown. See [aggregate output](public_candidates.json).

To reproduce from this folder, run the following with the same public XML used for the earlier fixture check.

~~~sh
python3 -B check_public_candidates.py /private/pinned-splunk.xml | diff -u public_candidates.json -
python3 -B ../2026-11-30/external_case/replay.py | diff -u ../2026-11-30/external_case/results.json -
~~~

The CrowdStrike pair replay again reproduced both published comparisons. A defensible public-data study should report those corroborated comparisons separately from the unlabelled Splunk ambiguity result, label the 72 GOAD cases as controlled, and keep known-label experiments separate from unlabeled workload counts. No pooled field accuracy, incidence of missing identifiers or frequency of valid closed batches can be computed from these counts.
