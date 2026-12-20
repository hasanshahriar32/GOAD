# Independent validation of certificate issuance and use

20 December 2026 · Study proposal and work log

**Decision under review.** Can an investigator safely identify the certificate request behind a successful domain sign-in from the evidence available at first review? The current [referee report](../2026-12-19/REFEREE_REPORT.md) shows why the decisive observation would be a naturally incomplete record with an independently known answer. All 66 successful local uses had complete KDC certificate fields. The lab's redactions measure sensitivity, not frequency.

## First findings

- Check the original 4887 version and SerialNumber before requesting a CA database export. Independently document the issuer mapping. Compare original and investigator views first, then add the export and report how often it supplies the first usable identifier, corroborates an existing one or disagrees. The [paired comparison](public_sources/README.md) found serials in 48 original issuances and zero in their selected copies. Treat that loss as a property of the research projection. Measure field loss at each site independently.

- The [Windows event dictionary](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/event-4768) and the [CA audit list](https://learn.microsoft.com/en-us/windows/security/threat-protection/auditing/audit-certification-services) distinguish ticket requests, enrollment requests and issued certificates. A complete ticket event can still be impossible to link if the CA request-to-leaf mapping is absent.
- A worthwhile first experiment compares original domain-controller events to the records investigators actually receive through their log pipeline. Test missing events, loss of fields and loss of CA mappings separately. A gap in the investigator view can occur even if the original is complete.
- Neither the existing [public-log screen](../2026-11-29/external_data_screen/SCREEN.md) nor the [published pair](../2026-11-30/external_case/README.md) supplies an independent consecutive series. Assess the collection process and keep the physical key separate.

## Where to get the data, in order

**Ask for introductions to people who can run a local study.** Begin with the [one-page invitation](PARTNER_BRIEF.pdf). The contacts below are public institutional routes checked on 20 December. None has agreed to participate. The directories establish contact routes only. No deployment, dataset, institutional approval or access permission is implied.

| Route | Who to ask for | Reason to approach them |
| --- | --- | --- |
| 1. Supervisor introduction to the [HSTU IT Cell](https://hstu.ac.bd/it_cell) | The directory lists Md. Ahmadul Hoque, Network Engineer, at ahmadul.itcell@hstu.ac.bd. Ask for a referral to the Windows identity or PKI custodian. | Fastest way to learn whether the study is locally feasible. A real university service operated independently of the authors is useful even at the authors' institution. Disclose that connection. |
| 2. [Bangladesh Research and Education Network](https://www.bdren.net.bd/contact) | Ask the general network contact noc@bdren.net.bd to route a university research collaboration inquiry to a member IT director. [BdREN lists HSTU among its members](https://www.bdren.net.bd/). | A separately managed university provides stronger evidence of transfer. Ask for an introduction, with no infrastructure details or subscriber data. |
| 3. [BGD e-GOV CIRT](https://www.cirt.gov.bd/) | General inquiry through info@cirt.gov.bd for an introduction to a willing audit or digital-forensics research partner. Avoid the incident-reporting channel. | A partner may be willing to run the analysis behind its own boundary. A selected case report is useful corroboration but cannot estimate a rate across ordinary sign-ins. |
| 4. Alumni or supervisor contacts at a managed desktop provider, university hospital or enterprise identity team | Ask whether an existing service uses smart-card domain logon, Windows Hello **certificate trust**, or Citrix Federated Authentication Service with a Microsoft CA. | Seek a team that runs both the identity workflow and a separate enrollment or endpoint audit trail. Certificate reuse in ordinary operation is a valuable outcome. |

A Citrix deployment is a particularly useful lead. [Citrix describes an existing user certificate being used without a fresh CA request](https://docs.citrix.com/us/en/federated-authentication-service/current-release/config-manage/security.html). It may yield repeated uses, which are a counterexample to a one-to-one batch assumption. Verify what the local logs actually record. [Microsoft distinguishes certificate trust, key trust and cloud Kerberos trust](https://learn.microsoft.com/en-us/windows/security/identity-protection/hello-for-business/deploy/). Passwordless access, a campus Wi-Fi certificate, a VPN, smart-card ownership or an AD domain alone cannot establish the study population.

See [source screening and new checks](DATASET_SCREEN.md) for public alternatives. My search found no public series that provides the complete denominator and independent labels required for this comparison. A restricted dataset could qualify if its custodian can perform the linkage and report the missing evidence locally.

## A message for the supervisor to forward

**Subject — Request for a local study of Windows certificate sign-in records**

> Dear IT and identity team,
>
> We are studying whether an investigator can trace a routine Windows sign-in to the certificate request that supplied it. Could you put us in touch with the person responsible for user-certificate enrollment and domain sign-in auditing?
>
> For now, a yes, no or unknown answer to the four questions in the attached page is enough. Please send no logs or system details. If the study is feasible and approved, your team could run a small offline comparison and review any aggregate findings before release. We need no remote access and propose no changes to your systems.
>
> Thank you for considering this request.

Use an institutional signature and the supervisor's name with permission. Attach only the invitation on first contact. Send the [offline packet](../../submission_files/CertGraph_Independent_Validation.zip) after the site requests technical details. No contact was made during this review.

## Recommended study

### 1. Check feasibility on a separate interval

After the institution's required research and data-governance review, have the site inspect **30 complete days** of existing data. Freeze dates, the source hosts and audit scope before counting. The [offline guide](../2026-11-29/independent_validation/FIELD_SCREEN.md) covers Windows Security XML and a minimal CSV projection. Run on-site using a clean extracted packet and a private working directory outside any Git checkout. An operator who cannot run code can supply an approved summary using the same definitions.

Ask for these five items, with inaccessible or unverified values marked unknown.

1. Number of successful 4768 events screened, number whose mechanism is confirmed to use a CA-issued end-user certificate, and reasons the rest are out of scope. Keep apparently eligible events with missing identifiers in the screening denominator. Reconcile with the sign-in service independently if possible.
2. Among source-confirmed uses, numbers absent from the investigator view, present but missing both direct identifiers, and present with at least one direct identifier. Count complete, partial and malformed fields separately. Compare loss only after the same interval, host coverage and forwarding grace period have been established.
3. Among relevant 4887 issuances or equivalent inventory entries, how many have a request-to-leaf mapping available to the investigator at first review? A complete sign-in identifier still needs an issuance-side mapping. A receipt event alone supplies no evidence of issuance.
4. How many uses have a genuinely independent answer, including repeated uses and parents missing from the observed candidate set? Document which records supplied that answer and which fields also entered inference.
5. How many operational groups exist, and how often are inventory coverage, distinct use and association integrity each independently supportable? Do not form groups by choosing four convenient successes.

**Branch on what the site can actually establish.** If there is no end-user certificate sign-in, seek a referral. If only the domain-controller view exists, a descriptive field-completeness audit is possible. If the CA and investigator views exist but physical labels are unavailable, study support, ambiguity and work deferred. If the independent key exists, assess physical errors too. If justified four-use sets are rare or absent, make per-use attribution and realistic evidence availability the main result. Keep joint assignment a conditional sensitivity study. A negative result about applicability is publishable evidence, with no guarantee of journal acceptance.

### 2. Run a consecutive observational study

Before opening outcomes, record the [study registration](STUDY_REGISTRATION.md). A practical starting design is a **new 90-day interval**, one independent operator initially and a second separately managed site if available. The 30-day and 90-day choices are planning defaults. Set the final interval from approval, retention and pilot volume before labels are viewed. Disjoint periods protect against choosing the most favorable weeks. Document shared administrators, images, upstream collectors and PKI.

- Enumerate consecutive source-confirmed successful certificate uses. Keep repeats as separate uses and group them under a site-private certificate code for analysis. Record all exclusions and missing follow-up. Count source-only cases in collection coverage even when there is no observed target to score. Never give a method the source event to fill a missing investigator record.
- Define the first investigator snapshot at a common cutoff, for example 24 hours after the event. Define the follow-up at seven days. Measure availability by actual intake times, stored snapshots or documented retrieval history. Event creation time cannot establish availability. If that history is absent, collect the snapshots prospectively or report a single observed cutoff. Allow the last case the full follow-up.
- Search the full prespecified issuer scope and look back far enough to include certificates issued before the study and still usable on a study date, including renewals. Document retention truncation. An empty or incomplete observed pool is a legitimate outcome. Record issuer, CA instance and log epoch separately when identifiers can recur. Neither serial alone nor request number across authorities identifies a certificate.
- Give the five methods the same eligible investigator-visible records at each stage. Apply the common issue-before-use requirement in the [per-use protocol](../2026-11-29/independent_validation/PROTOCOL.md) with defensible clock bounds. Include unresolved cases and count exclusions with uncertain ordering. Record delays, missing original events, field transformations and unavailable bridges separately. Restrict the batch analysis to natural, non-overlapping groups prespecified by the operator.
- Two reviewers independently judge the evidence at each cutoff. A different custodian owns the physical answer. Freeze, retain receipts separately and reconcile before releasing predictions or future data. Report reviewer roles, original disagreements, reconciliations and any unavoidable role overlap. Store private inputs outside the repository. Return only site-approved aggregates with complementary suppression for small cells.

### 3. Create credible ground truth without a circular test

The private truth record should establish **both edges**. An enrollment service or operator receipt independently binds the issuing authority and request number to the delivered public certificate. A separately recorded endpoint selection or witnessed isolated sign-in binds that certificate to the specific successful use. A session correlation record or a dedicated observed transaction must rule out ambiguity. A certificate merely present on the device, a close timestamp, a shared username, or an algorithm's own CA join is insufficient.

[Microsoft documents the request number available to an enrollment client](https://learn.microsoft.com/en-us/windows/win32/api/certcli/nf-certcli-icertrequest-getrequestid) and [the issued certificate returned for the same request](https://learn.microsoft.com/en-us/windows/win32/api/certcli/nf-certcli-icertrequest-getcertificate). These describe possible receipt fields. They do not guarantee historical receipts exist. If the original CA database is the only request-to-leaf source, disclose the shared dependency. Where an endpoint uses only the KDC fingerprint to corroborate the session, report it separately from truly independent labels. Mark unresolved physical cases unknown and retain known parents outside the observed pool.

**Check whether both links can actually be established.** The [laboratory reconstruction](receipt_check/README.md) reproduced 66 labels from client receipts, yet 60 of 72 enrollments shared signed request bytes with another enrollment. For a prospective study, retain the request number and the identity of the actual returned leaf together at enrollment. A saved request or public key alone cannot reliably select one issuance. Freeze the reviewed record set before comparing it with later evidence. Include a count of uses of certificates issued before the observation window.

For a site using Citrix FAS, inspect the locally available fields before enrolling it. The [Citrix log reference](https://docs.citrix.com/us/en/federated-authentication-service/current-release/config-manage/troubleshoot-logon.html) documents the user, role and authority on S121, while S304 identifies a certificate by thumbprint during a key operation. The documented S121 message lacks a request number and leaf identifier. An S304 operation alone cannot prove which successful ticket it served. Require a separate enrollment binding and a session-level link to the successful use. If either is unavailable, retain the use with unknown truth. The [service workflow](https://docs.citrix.com/us/en/federated-authentication-service/2503/config-manage/security.html) also allows the service to reuse an existing certificate, so a new enrollment for each launch would be an unsafe assumption.

If ordinary investigators could see a corroborating receipt, provide it to **every** method. A withheld truth-only record must be genuinely outside the operational view. When all three batch premises can be established only after obtaining records that themselves identify each link, report zero incremental batch benefit. That is a central test of the research claim.

### 4. Fallback when the organization cannot share historical data

A cooperating site can run a **prospective, witnessed workflow pilot** during an approved routine enrollment or renewal, using its existing nonprivileged test identities and ordinary sign-in procedure. An independent operator keeps the enrollment receipt and witnesses the certificate selection and successful domain sign-in. Include an ordinary later reuse where permitted. The investigator team receives only the evidence normally available at each cutoff. No exploitation, privilege changes, intentional security failures or induced logging gaps are needed.

A series drawn from routine service with consecutive enrollment and site-controlled labels supports field feasibility. A scheduled demonstration with dedicated accounts is a controlled partner pilot. A separate site lab is external replication. Neither scheduled case selection nor an additional GOAD forest measures the frequency of natural gaps in production. If only investigators are available, the [existing investigator pilot](../2026-11-29/investigator_pilot/) can study effort on fixed packets, a separate human outcome.

## How to report the result

| Estimand | Numerator and denominator | Interpretation |
| --- | --- | --- |
| Source visibility | Confirmed source uses present in the investigator snapshot / all confirmed source uses | Conditional on source coverage. Inaccessible source data make the rate unavailable. |
| Identifier loss | Matched uses losing both usable direct keys / matched uses with a usable source key | Keep missing entire events separate. An issuer and serial together or a fingerprint can supply a direct key. |
| CA coverage | Inventory issuances with a usable request-to-leaf row by the cutoff / relevant inventory issuances | A use-level coverage estimate additionally requires a known physical parent. |
| Unsupported claims | Unsupported definite links / support-assessed uses | Primary stage-1 paired contrast compares reference against strong SQL. Also report correct supported coverage and deferrals. |
| Physical errors and benefit | Wrong definite, correct definite and true-parent retained / uses with an independent physical key | Show how often a key was obtainable. Tabulate each method's errors among its known definite choices as well. |
| Incremental joint value | Additional correct links and additional wrong links versus direct match on the same groups | Show screened groups, eligible groups and opportunities with natural missingness. Count correct links lost and wrong links avoided too. |
| Practical burden | Candidate pairs per use and withdrawals on paired follow-up | Measuring analyst time requires observed, separately assigned investigator tasks. |

Publish per-site and per-block denominators. Keep stage, case and method comparisons paired. Repeated uses, one enrollment batch and a common collector failure can share a cause. Do not multiply the sample size by methods, cutoffs or artificial masks. With few clusters report counts and discordant pairs, avoiding a population precision claim. For an explicit missing-label check, if a method made D definite choices, W were verified wrong and U remain physically unknown, the fraction wrong among definite choices lies between W/D and (W+U)/D for D greater than zero. This range shows how much unresolved truth could change the conclusion.

For planning only, if independent observations had a 1% chance of the event of interest, 299 would give at least a 95% chance of seeing one. At 0.1% the analogous number is 2,995, from 1 − (1 − p)^n. These are discovery calculations, not a power analysis or submission threshold. The relevant opportunity may be much rarer than a missing field. Estimate the joint rate of natural ambiguity, independent labeling and justified batch closure in the pilot before committing to a comparative study. Use a prespecified collection end even if every record is complete.

## Current decision

**Hold a claim of field superiority.** The local audit now distinguishes six retrospectively recoverable associations from 12 unavailable throughout the original cohort exports. There is still no independent production series or reliable population rate. The strongest next paper could report when ordinary collections lose the evidence needed for attribution and when cautious deferral avoids a wrong link. If no natural benefit appears, present that result plainly.
