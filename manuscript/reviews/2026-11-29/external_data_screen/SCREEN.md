# Independent public evidence for certificate issuance-to-use linkage

29 November 2026. One third-party fixture supported a replay of the identity decisions. None of the screened materials supplied an independently checkable issuance-to-authentication answer for scoring that replay. The released Windows data products below were chosen because they name AD authentication or certificate services. The search was purposive and does not establish the absence of an eligible dataset elsewhere.

An eligible **labelled** case needs a recorded successful certificate authentication, a pool of observed issuances from the relevant authority, and independent evidence identifying the issuance that supplied the authenticated certificate. Examples of adjudication evidence include a retained public certificate with a traceable request identifier and matching KDC fingerprint, or a separately recorded case inventory that establishes the same pair. A nearby request time, a shared account, an analytic alert or a scenario description cannot supply an independent label for this comparison.

## External Windows log replay

Splunk's public fixture contains six CA request events (4886), six issuance events (4887) and one successful certificate-based initial Kerberos authentication (4768, status 0, preauthentication type 16). The CA issuance records expose a request number and a subject key identifier. The KDC record exposes the issuer name, serial and certificate fingerprint. Its fields do not include a subject key identifier or a CA request number. The CA host name was left distinct from the authenticated certificate's issuer name. The six request events describe submissions and contribute no additional issuances. The repository describes the collection as an Attack Range test. [Publisher metadata](https://github.com/splunk/attack_data/blob/8c0e2c6d6354626494c25c8c76c7dd9ad6d552cb/datasets/attack_techniques/T1649/certify_abuse/certify_abuse.yml) · [Pinned Security log](https://github.com/splunk/attack_data/blob/8c0e2c6d6354626494c25c8c76c7dd9ad6d552cb/datasets/attack_techniques/T1649/certify_abuse/certify_esc1_abuse_winsecurity.log)

| Projection | Method | Candidate CA request IDs | Definite links |
| --- | --- | --- | ---: |
| Identity fields only | CertGraph | 2, 3, 4, 5, 6, 7 | 0 |
| Identity fields only | Guarded SQL | 2, 3, 4, 5, 6, 7 | 0 |
| Identity fields only | Strong-identifier SQL | Empty | 0 |
| Printed UTC timestamps treated as exact | CertGraph | 2, 3, 4, 5, 6 | 0 |

Request 7 was issued 5 minutes and 10 seconds after the KDC event by the printed clocks. The fixture supplies no cross-host clock-error bound. The timestamp row therefore illustrates sensitivity to that assumption. Only the reference implementation evaluates time. Neither account strings nor proximity determined any match. Direct inspection of the same directory's two companion PowerShell records and 23 Sysmon records found no occurrence of the KDC serial or fingerprint in their published hexadecimal spelling. The release includes no labelled request-to-use pair or matching public leaf in that directory. These results characterize abstention on one external authentication. The presence of the true issuance in either candidate set, and the correctness of abstaining for the physical case, remain unscored. [Publisher's fixture directory](https://github.com/splunk/attack_data/tree/8c0e2c6d6354626494c25c8c76c7dd9ad6d552cb/datasets/attack_techniques/T1649/certify_abuse)

### Reproduction

Run the command below from the GOAD repository root. It downloads the 12,490-byte public XML payload and checks SHA-256 against the publisher's pinned Git LFS object before parsing. One optional positional argument supplies an offline copy. The script uses the manuscript's existing reference and SQLite implementations. No VM is required.

```sh
.venv/bin/python manuscript/reviews/2026-11-29/external_data_screen/check_splunk_fixture.py
```

Expected SHA-256 is `eff127ee1bff7e55f2413f4a344bb28121f560720a694e73f54450285586f15f`. The identity-only run sets all observation times to zero to remove temporal filtering. The timestamp run compares recorded UTC times with zero assumed error. Both runs use only fields present on the corresponding event.

## Other sources screened

| Source and level of inspection | Evidence available for the endpoint |
| --- | --- |
| Splunk T1649 atomic test. Parsed the 4886, 4887, certificate lifecycle and CAPI2 XML files at the same commit. | The single request and issuance in these two Security files use request ID 7 in February 2023 on another host/domain. Across the two other files there are nine lifecycle records and 18 CAPI2 records. None contains the serial or fingerprint of the June 4768 in its published hexadecimal spelling. Joining the two tests on request number would conflate unrelated cases. [Atomic fixture directory](https://github.com/splunk/attack_data/tree/8c0e2c6d6354626494c25c8c76c7dd9ad6d552cb/datasets/attack_techniques/T1649/atomic_red_team) |
| LANL Unified Host and Network Data Set. Checked the publisher's event allowlist and field dictionary. | Its Windows release includes 4768, but the allowlist omits 4887, and the published fields omit certificate fingerprint and serial. The documented release cannot score the primary endpoint. [LANL schema](https://csr.lanl.gov/data/2017/) |
| LANL Comprehensive, Multi-Source Cyber-Security Events. Checked the publisher's schema, sample records and label definition. | The authentication table identifies users, hosts, authentication and logon types, times and outcomes. Its red-team labels concern user/host activity. The published schema supplies neither a CA issuance table nor certificate-specific case labels. [LANL schema](https://csr.lanl.gov/data/cyber1/) |

For an independent accuracy estimate, a partner could retain its issuance-to-use answer locally and release only blinded case evidence plus scored counts. Recording all eligible uses over a defined window would allow the partner to report how often ground truth was recoverable, including cases omitted from accuracy scoring. The accompanying investigator materials address a distinct outcome, how people interpret available evidence.

## Subsequent check of a publisher-documented pair

A second independent publisher provides enough information to check whether two displayed authentications used the one certificate issued under request 10. The CA database and KDC serials support one match and one exclusion. Withheld certificate fingerprints corroborate both. The report illustrates 4887 events for other requests, so the positive case uses the CA's issued-certificate list as its issuance anchor. This adds a checkable external pair while leaving the second authentication's actual parent and the full candidate population unknown. [Evidence, figure locators and offline reproduction](../../2026-11-30/external_case/README.md)
