# Independent certificate-lineage adjudication

This kit compares five frozen per-use methods on the same independently supplied, previously recorded evidence. The roster and snapshots shipped with it are empty. The software fixture in `test_adjudicate.py` contains invented records for testing. Neither file set contributes external validation cases to the paper.

## Question and population

Among successful certificate authentications for which observed issuances precede use, how often does each method name an issuance that the available records cannot support? How often does it recover the physical issuance, including as an unresolved candidate? Outcomes describe the contributing setting and selection interval.

Before opening outcomes, the site custodian records the site code, eligibility window, boundaries of the issuer and capture systems, time unit and clock-error determination, candidate lookback interval, stage cutoffs and any retention losses. Freeze that description, the protocol and implementation version by recording their hashes in a dated site record. Sample consecutive eligible KDC uses or record a prespecified probability sampling rule. Keep every screened case in the roster. Describe site independence from the original lab, who obtained the evidence, and whether anyone who developed the method participated in labeling.

Include a target when the custody record identifies successful certificate preauthentication (15, 16 or 17), and the prespecified source and time window can be reconstructed. Include difficult, empty and partially populated candidate sets. Include all observed candidate issuances in that window regardless of completeness or apparent compatibility. For this *identity* comparison, the upper time bound for each successful observed issuance must precede or equal the target's lower bound. The reference implementation can use time bounds. The two SQL methods implement identity linkage only. Screen primary eligibility from stage 1 alone. Exclude cases outside this common ordered subtask at stage 1 from the paired estimate and list their count and reason in the screening flow. If stage 2 is missing or falls outside the ordered subtask, retain the primary case, record followup as unavailable, and put the reason in the roster reason column. Define follow-up at a common cutoff and record why it is missing in the site record. Use blocks that reflect shared capture sessions or operational windows.

## Input and custody

Make a project-private copy of `roster.csv` and `evidence.jsonl`. Use opaque case, record, site and block codes. Preserve join-equivalence, issuer namespaces and natural missingness when pseudonymizing. An issuance record ID has the same meaning across the case snapshots and physical scoring key. Do not encode scenario, outcome, true pairing or acquisition site in the blinded IDs. Never place certificate private keys or production credentials in the inputs.

The roster columns are case_id, site, block, disposition, reason, auth_id and followup. An included case has a target authentication ID and followup of available or unavailable. Record the reason for unavailable follow-up, including a stage 2 ordering conflict. An excluded case has a reason, empty auth_id and empty followup. Specify stable rules for screening exclusions and report their counts; physical truth can remain unknown on included cases.

Each JSONL object has case_id, integer stage (1 or 2) and a records array. Stage 1 is the evidence present at the first cutoff. Stage 2 is a complete second snapshot, including any records retained, added or removed by its cutoff. A record carries record_id, kind (issuance, bridge or authentication), and time (a two-number interval on the site's common clock). Issuance and authentication require success (true, false or null). Authentication also requires preauth_type (integer or null). Optional string fields are issuer, request_id, serial, thumbprint and skid. Use an empty string or omit an unavailable identifier. Serial, thumbprint and skid take hexadecimal text. Record the source and uncertainty of both time bounds rather than assigning identical default times. A correction that replaces a record gets a fresh record ID. The custodian retains a private audit map from record codes to original records, including provenance for pseudonymized fields.

## Freeze order and blinding

Use Python 3.10 or newer in the extracted kit or GOAD checkout. All commands below run in this kit directory. WORK stands for an existing private working directory containing the two populated input files.

```sh
python3 adjudicate.py prepare WORK/roster.csv WORK/evidence.jsonl WORK/packets
python3 adjudicate.py predict WORK/roster.csv WORK/evidence.jsonl WORK/predictions.json
```

Keep predictions, roster, physical evidence and future stages with the custodian. Supply only `packets/stage1/evidence.jsonl` and its blank support form to the support adjudicators. Freeze the stage 1 judgments and record the printed digest in the dated study record before releasing stage 2 material. Separately freeze stage 2 judgments. For each stage, two qualified adjudicators can label independently on separate copies, mask method output, retain original forms and reconcile disagreements with a recorded rationale. Use the reconciled form for each freeze. Report the actual number and roles of adjudicators, initial disagreements and the resolution procedure. If feasible, use distinct adjudicators for the two stages. Record any repeat exposure.

```sh
python3 adjudicate.py support WORK/roster.csv WORK/evidence.jsonl 1 WORK/packets/stage1/support.csv WORK/first.json
python3 adjudicate.py support WORK/roster.csv WORK/evidence.jsonl 2 WORK/packets/stage2/support.csv WORK/second.json
```

Each support form asks what the observed packet alone justifies. Use unique with the supported observed issuance ID when the packet identifies one issuance. Use defer when the evidence warrants abstention, including insufficient identifiers, conflicts, plausible missing identifiers or an empty candidate set. Use indeterminate if a reviewer cannot make a defensible stage judgment. Cite the packet record codes (or packet identifier for a missing field), and explain the specific identity comparison or unresolved ambiguity. Never label from predictions or an answer key.

A distinct custodian or reviewer records physical truth in `packets/physical.csv`, using independent evidence held outside the two method snapshots, such as the actual public leaf plus a documented issuer-side mapping from that leaf to its request. Record how evidence establishes the specific use, preserves issuer uniqueness and identifies the issuance. Disclose shared source fields with the method inputs. Use known only for a defensible unique physical issuance, with a stable ID even if it is absent from both snapshots. Use unknown with the reason and a locator for the custody record otherwise. Agreement of method output with itself cannot establish physical truth. Keep the physical key private until the support freezes are complete.

```sh
python3 adjudicate.py labels WORK/roster.csv WORK/evidence.jsonl WORK/packets WORK/first.json WORK/second.json WORK/labels.json
python3 adjudicate.py score WORK/roster.csv WORK/evidence.jsonl WORK/predictions.json WORK/labels.json WORK/score.json
```

The programs use new output paths and bind each frozen file to the inputs and implementation using SHA-256. Retain the printed hashes independently at each step. Access controls, recorded dates and the reviewer's custody procedure provide the blinding and timing assurances. A local hash alone supplies neither.

## Reporting

Prespecify stage 1 as the primary comparison. For each method report unsupported definite links over all support-assessed cases, supported definite links over support-unique cases, abstentions as stages minus definite, true candidates retained over physical-known cases, and candidate pairs examined as a descriptive search burden. Candidate counts are potential review work. The output includes the physical error count among known cases, explicit counts of unknown support through support_indeterminate, and all four paired unsupported-definite cells for the reference and strong SQL. Report the signed paired difference as (reference-only minus strong-only) divided by support-assessed cases, alongside both correct definite coverage measures. State zero denominators as unavailable. A supported decision can still disagree with physical truth, and a physically correct guess can be unsupported.

Report stage 2 independently with its follow-up coverage. Show the screening flow and block-level results, reference versus guarded SQL discrepancies, and changes in chosen or retained issuance for each paired follow-up. Use the frozen per-case predictions and labels to inspect unexpected results. Report physical-known and support-assessed denominators by site, block and stage. Account for clustering by site, block and repeated use before reporting uncertainty; repeated method evaluations are paired. With one or few sites, emphasize descriptive paired counts and avoid population prevalence claims. This retrospective case evaluation measures method decisions. Investigator time or decision benefit requires actual investigator observations under a separately assigned study.

Run the self-test with `python3 -B -m unittest discover -v`.

The additional local-elimination comparator accepts a unique strong match or, when no strong match exists, a sole compatible issuance. It records which branch supplied its answer. Conflicting evidence triggers abstention. Its support and physical outcomes are scored on the same cases and at the same cutoffs as the other methods. Leave a physically known outside-pool parent in the physical scoring sheet even when the local comparator selects an observed substitute. The primary paired contrast remains reference versus strong SQL. The joint assignment requires a separate batch-level completeness and distinct-use assessment.

### First-cutoff freezes and screened denominators

Assign one authentication target per case. Its opaque event ID must be unique within a site over the full enrollment window, including across collection blocks. Use a code that preserves the distinct host, log epoch and event number where the original record number is only locally unique. Two authentications using the same certificate can appear as distinct targets. Multiple copies of one authentication cannot supply additional cases.

For a prospective first cutoff, the custodian can run `adjudicate.py prepare WORK/roster.csv WORK/evidence.jsonl WORK/early --first-only` and then run the usual stage-1 support command with `WORK/early/stage1/support.csv`. Leave followup blank until ascertainment, and include the complete eligible stage-1 roster and observed records at this cutoff. This preparation produces only the first-stage packet and form. Later prepare the full roster and snapshots in a fresh packets directory and perform the remaining freezes. A stage support file binds the case IDs, site/block and target IDs and canonical evidence at that cutoff. Changes confined to follow-up availability or stage-2 records leave the stage-1 support freeze valid. Combined predictions and outcome-label files bind both final input files. For retrospective studies the separation protects the adjudicators' view; a reproducible hash alone cannot establish who had access to which data or when collection occurred.

Retain each printed file digest in a separately controlled study record at freeze time. Before combining labels, run `python3 adjudicate.py check-receipt WORK/first.json DIGEST_FROM_RECORD` and repeat for the second support file. Before scoring, check both the predictions and combined labels against their independently retained receipts. The command exits with an error if the bytes differ. Use the custodian's retained digest for the comparison. An internally self-consistent altered file and a newly calculated receipt cannot prove that the original freeze was preserved.

The estimates contain rows for both stages at overall, site and block level, including sites or blocks that screened cases but had no eligible observations. Each row reports screened cases, included primary cases and observations available at that stage. Counters stay zero in empty cells. The paired difference is null when its support-assessed denominator is zero. A completely empty roster remains an unused kit and cannot generate a study result.

## Batch-level assessment for joint assignment

Use the existing per-use protocol for every eligible authentication. The joint comparison adds a separately adjudicated question. Did the evidence available at this stage justify treating these uses as a closed batch? Record naturally occurring groups from a prespecified collection window. For direct comparison with the manuscript, use the four-use and four-issuance design. Keep a count of all groups screened, including those with different counts, shared certificates, missing sources or an unknown inventory. Apply the same stage cutoffs as in the per-use study.

The custodian keeps a mapping from each opaque batch code to its four case IDs and four observed issuance IDs. Each support reviewer independently copies `batch_review.csv`. For each stage and batch, record three judgments using `yes`, `no` or `unknown`.

- **Inventory coverage.** Check whether independent collection records account for the true issuances in the declared scope. Cite the inventory source, coverage window and any known omissions. Four observed records, or one feasible assignment, cannot demonstrate complete capture.
- **Distinct certificate uses.** Check whether the evidence establishes a different certificate for each use. A repeated use rules out a bijection. If one of the KDC records omits its certificate identifiers and there is no contemporaneous corroboration, record unknown.
- **Association integrity.** Check that the CA request-to-certificate associations relied on are corroborated by an independent source, or record the conflict or missing corroboration. If a corroborating observation already supplies a direct match, give that observation to all methods and count it separately from links obtained solely by joint elimination.

In each basis field, record the evidence locator and what it establishes, or the reason the judgment is unknown. Keep the follow-up and the physical answer key separate from the initial support packets. Freeze each reviewer's original batch sheet with its accompanying stage support sheet. Reconcile differences and record the reason without consulting predictions or the physical labels.

Score joint assignment in two ways. For the primary policy, permit forced links when all three premises are supported at that stage and a feasible assignment exists. Record a deferred decision for an unsupported premise or when feasible assignments disagree. Report the reason. For the exploratory comparison, show what the same rule would have returned if it assumed the batch was closed. Report those outputs separately. Use the same staged candidate sets and physical scoring key as the per-use comparison. Report screened batches and their eligibility, per-method correct and wrong definite links, unresolved uses, true-candidate retention, and changes after follow-up. Report by batch and site. Keep all of the screened but unsupported groups in the eligibility denominator. The per-use scorer and the batch scorer use the same frozen physical labels. The batch scorer reports physical outcomes separately from judgments of per-use support. The repeat-use, missing-parent and transposition results already in the manuscript come from constructed controls on the lab records.

## Operational details for the field comparison

The five per-use methods are the reference guard, its guarded SQL implementation, strong SQL, local exclusion and direct match with deferral. Direct match accepts a single strong match in the absence of conflicting evidence. Otherwise it defers and retains the compatible set. Local exclusion can also select a sole weak candidate. Keep the direct-match comparison even if its results are unfavorable. Record whether the method comparison produces any incremental correct links, additional wrong links or only changes the number of candidates.

Use the [screening guide](FIELD_SCREEN.md) before any follow-up extraction. The screener never populates method inputs or outcomes automatically. A custodian must establish the enrollment scope, chain of custody, real availability and time bounds, and maintain a key separate from the evidence. A complete record of each method's observations and a complete inventory of real certificates are different requirements.

### Joint decisions at two cutoffs

For each stage copy the two blank CSV forms into the private study folder. Use one row in groups1.csv per **natural** group screened. Site, block and batch together form the stable identifier. Set stage to 1. Use disposition **excluded**, a reason code and empty case_ids for any group outside the four-use design. For **assess**, leave reason empty and enter the four case IDs separated by a vertical bar, for example C1|C2|C3|C4. The observations must be for the same block, share the identical non-authentication records and include exactly four successful issuances from one identified authority. Use stable, unique, issuer-scoped request codes when available. Do not restrict a larger inventory to four. Record observed reuse as an assessed group with distinct_certificate_uses set to no when the four-by-four shape applies.

For reviews1.csv use the reconciled batch_review.csv sheet, one row per assessed group. Each basis field needs a local evidence locator and explanation. The original independent reviews and their dated receipts stay with the custodian. Reconcile support before seeing method output or the physical key. After freezing stage 1, repeat at stage 2 with the same groups, codes and members. A group no longer assessable gets an excluded row with the reason and no review. Keep initial exclusions excluded. A wholly unavailable follow-up still needs the exclusion rows and a review file containing its header. With zero screened batches, report zero and skip both batch commands. Per-use analysis continues.

Run the first command while follow-up and physical labels are sealed. Run the second only after stage-2 review. Keep each file and its printed hash in separate custody. Use the per-use label procedure above after both reviews. Verify the two stage hashes and labels against the independently retained receipts with adjudicate.py check-receipt before the last command. All files here are local, including the score, which contains case codes and reasons.

~~~sh
python3 -B batch_score.py freeze WORK/roster.csv WORK/evidence.jsonl 1 WORK/groups1.csv WORK/reviews1.csv WORK/b1.json
python3 -B batch_score.py freeze WORK/roster.csv WORK/evidence.jsonl 2 WORK/groups2.csv WORK/reviews2.csv WORK/b2.json
python3 -B batch_score.py score WORK/roster.csv WORK/evidence.jsonl WORK/b1.json WORK/b2.json WORK/labels.json WORK/batch-score.json
~~~

The scorer enumerates bijections of the four **guarded** sets, exactly as in the article. For a feasible batch it keeps each use's union of feasible parents and selects only singletons. The reviewed rule requires three yes judgments. The assumed rule ignores the judgments for sensitivity analysis. Both defer on conflicting inputs or infeasibility. A blocked decision retains the per-use guarded candidates for review. An infeasible assignment therefore has zero solutions and may still have local candidates. A positive distinct-use review contradicting a repeated fingerprint or issuer–serial stops the freeze for reconciliation.

For each stage report screened, excluded by reason, assessed, eligible, infeasible and uncertain groups. The summary reason gives precedence to conflicts, then infeasibility, then no and unknown judgments. Count the individual premise failures separately in the frozen sheets because these can overlap. An eligible group can remain ambiguous. Site null in estimates means all sites combined. A group with no evaluated uses has empty method counts. Known and unknown physical keys stay separate. Deferrals include unknown cases. Report correct, wrong and retained over known keys and unknown definite links separately. Use the per-group and change records for paired analysis, keeping both stages paired within a case. A joint conclusion has additional premises, so per-use support judgments alone cannot label it as justified. No opinion about malicious intent follows from the linkage.
