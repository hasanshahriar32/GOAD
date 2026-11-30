# External certificate record comparison

CrowdStrike's 2023 forensic report provides one fully specified CA database row and two published successful certificate authentications at the same CA. We asked a pairwise question for each authentication. Did it present the certificate issued under request 10? We compared issuer and serial during inference and reserved the certificate fingerprint for checking the answer. These are different fields on the same certificate. This is externally produced cross-record evidence from a selected worked example. The study team did not possess the raw certificate or independently adjudicate the source investigation. [Publisher PDF, CA database row](https://www.crowdstrike.com/wp-content/uploads/2023/12/investigating-active-directory-certificate-abuse.pdf#page=10)

| Published evidence | Transcription and use |
| --- | --- |
| Figs. 4–5, pp. 7–8 | The CA console supplies the issuer context and an entry in the issued-certificate list for request 10. Its displayed serial is truncated and is omitted here. |
| Fig. 10, p. 10 | The database row associates request 10 with a complete serial and fingerprint. The issued list and the database row are two views of the same authority. |
| Fig. 21, p. 17 | A successful event 4768 with preauthentication type 16 has the matching issuer, serial and fingerprint. Fig. 13, p. 12 also prints these certificate values. That second depiction is used to check the transcription. |
| Fig. 23, p. 18 | A different successful event 4768 with preauthentication type 16 identifies a different serial and fingerprint at the same issuer. The study can exclude request 10 for this use. Its actual parent is unlabelled. |
| Figs. 16–17, pp. 13–14 | The illustrated 4887 events concern requests 12 and 21. Neither establishes issuance event 4887 for request 10. Request identifiers, certificate-serial suffixes, account names and nearby figures cannot establish alternative parent links. |

The transcription was checked against the figures embedded in the original PDF. The SHA-256 of the PDF is recorded in records.json. Indexed OCR of the small print contains character errors. The reviewer files contain the relevant public fields and figure locators. They do not reproduce the PDF. [KDC record, Fig. 21](https://www.crowdstrike.com/wp-content/uploads/2023/12/investigating-active-directory-certificate-abuse.pdf#page=17) · [KDC record, Fig. 23](https://www.crowdstrike.com/wp-content/uploads/2023/12/investigating-active-directory-certificate-abuse.pdf#page=18)

## Replay and results

Both KDC uses were evaluated independently against the one documented request. Equal time intervals isolate identity and make no claim about the source clocks. All four per-use methods were evaluated on the same observations. The primary manuscript rule normally anchors an issuance to event 4887. Here the CA issued list establishes that the request reached issuance. For the audit-event-only control we give the methods the database enrichment row without the request-10 issuance anchor. These comparisons ask about evidence present in the publication, not the completeness of the producer's live logs.

| Evidence shown to the methods | Authentication in Fig. 21 | Authentication in Fig. 23 |
| --- | --- | --- |
| Issued-list entry and CA serial | All four select request 10. The held-out fingerprint agrees. | All four exclude request 10. The held-out fingerprint differs. |
| Issued-list request number and issuer only | The guard and guarded SQL retain one candidate and defer. Strong SQL returns none. Per-use elimination names request 10. | The same method decisions occur for a certificate known to differ from request 10. |
| CA enrichment without a corresponding issuance anchor | All four return no candidate. | All four return no candidate. |

The second row deliberately removes CA-side serial information, including the truncated visual hint. It does not simulate a measured operational loss rate. Two displayed authentications do not supply a representative sample, and the label does not establish the correct substitute for the second authentication. The external field roster remains separate and empty.

From this directory in the extracted reviewer supplement, use Python 3.10+ and the cryptography dependency already used by the transfer replay.

```sh
python replay.py > reproduced.json
cmp reproduced.json results.json
```
