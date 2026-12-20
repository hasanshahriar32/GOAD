# Local feasibility check for IT and audit teams

The first question is whether your established Windows domain sign-in process uses an end-user certificate from a local issuing authority. Smart cards and certificate-trust deployments can qualify. Confirm the mechanism with your identity administrator. Wi-Fi client certificates, public web certificates, ordinary password sign-ins and a certificate installed only on the domain controller do not establish an eligible user sign-in. A preauthentication number alone is insufficient.

## Minimal request

Please start with the [one-page invitation](../../2026-12-20/PARTNER_BRIEF.pdf) and a yes, no or unknown answer to its questions. Access to records is optional at this point. Any counts require the appropriate site and research permissions first. Run locally on an approved, fixed interval of existing exports. A suggested feasibility window is the last 30 complete days, frozen before inspecting results. Use the same source hosts and UTC interval for both views. Finish the usual forwarding grace period before comparing them. Record gaps and filters. Keep raw inputs, findings and audit keys inside the organization.

### Accepted records

Use source Windows Security Event XML, a single Event, an Events wrapper, or adjacent Event elements. UTF-8 and BOM-marked UTF-16 are supported. Binary EVTX, rendered messages, compressed archives and JSON are outside this reader. Alternatively export the exact columns in screen_columns.csv as CSV, one event per row. Keep blank columns in the header. Original values may stay private at the site. Use the same stable host tokens in both views. Exclude personal fields from the projection.

| Column | Meaning |
| --- | --- |
| Computer, Channel, EventRecordID, SystemTime, EventID | Original host or stable token, Security, original record number, source UTC timestamp in the same exact representation in both views, and event number. Preserve source values when forwarding. |
| Status, PreAuthType | The original 4768 result and type in decimal or 0x notation. Leave unknown fields blank. |
| CertIssuerName, CertSerialNumber, CertThumbprint | Original 4768 certificate values. A serial is hexadecimal. The screen expects a 40-hex-digit Windows fingerprint. Blank, malformed or differently encoded values require local review. |
| RequestId | The CA's request reference on 4886 or 4887. The ID is scoped to its issuing authority. A 4886 receipt does not establish issuance. |
| SerialNumber | The serial in the original 4887 event or the corresponding field in the investigator view. Keep it separate from CertSerialNumber on 4768. Leave it empty if the record lacks the field. Never fill it from the CA database. |

Use one invocation per site and log epoch. Split restored machines or reset logs into separate intervals. Preserve the same source event identity in the forwarded copy. When identifiers are replaced or timestamps are rounded, report separate counts and **do not pair**. The script collapses equal projected rows at a source host and Security record number. Differences at the same slot in one view stop processing. Cross-view timestamps and event types must match for common keys. A source key absent from the second file is an unmatched record, which may arise from collection scope, latency, field mapping or loss. The screen cannot determine which explanation applies.

### Run offline

From the independent_validation folder, with Python 3.10 or later, replace the example paths with approved local files. The first and second commands are alternatives. Multiple overlapping input files are allowed. Avoid double counting when splitting large inputs. The program keeps one projection per targeted record in memory. Start with one day if necessary. Counts go to standard output.

~~~sh
python3 -B field_screen.py /private/source.xml /private/ca.csv
python3 -B field_screen.py /private/original.csv --forwarded /private/investigator.csv
~~~

`events_4768` counts all targeted ticket records. A successful 4768 with preauthentication 15, 16 or 17 enters the preliminary screen. Confirm the credential type and certificate scope locally. Audit successes with other preauthentication and certificate evidence separately. Check failures and unknown status for collection problems. An empty or unusable export fails the check. A file with only CA records cannot establish that sign-ins were absent.

The screen splits eligible signals into complete triples, usable issuer–serial only, usable fingerprint only and neither direct key. These are syntactic checks. Missing one component can leave a direct key intact. Repeated thumbprints summarize repeated observations in this window. They do not establish why the certificate recurred. In paired output source_with_direct_key counts only matched source events. Divide lost_all_direct_keys_in_matched by this count. Divide absent_in_forwarded by source_screen_successes. Show nonmatching and changed fields separately. Use unavailable for a zero denominator.

### What the screen cannot decide

Inspect event 4887 in the original XML and the matched copy. Record the event version and the independent mapping of the CA host to the certificate issuer. A serial is meaningful within an issuer. Compare issuances_lost_serial and issuances_changed_serial against issuances_comparable_with_source_serial. A missing event is counted separately. The previous CSV header without SerialNumber is accepted as unobserved and excluded from this comparison. A syntactically valid value can still be incorrect.

A 4887 request number by itself does not tie a certificate to a use. Independently inventory the availability of request-to-leaf rows in the operational CA export at each cutoff. Record the number of observed issuances with a usable mapping, separately from the number of sign-ins with a usable KDC identifier. Document whether original event coverage can be checked. Keep true missingness, failed parsing, filtering, missing sources and unknown status separate. Do not substitute zeros for inaccessible sources.

A first reply can be the four yes/no/unknown answers alone. Suppress small cells and their inferable complements according to site policy. Never release raw logs, per-case scores, physical labels, private keys, unique identifiers, file paths or customer names. The supplied code has no network or upload function. The site decides which summary, if any, may leave.
