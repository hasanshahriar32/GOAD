# Linkage under a closed-batch assumption

Can an investigator assign missing links by reasoning across the whole batch? This retrospective sensitivity analysis reuses six four-use batches from a single controlled transfer workload. A closed batch contains every relevant issuance, and each recorded authentication has a parent among them. We additionally impose distinct parents for the four uses. The four observed fingerprint values and four issuer–serial combinations were distinct within every batch. This supports the distinct-parent premise for these records. It leaves open whether all relevant issuances have been collected in a field deployment.

For each batch we withheld every subset of its four CA export rows. The issuance and authentication observations were available at every mask. We used the existing projection and reference, guarded SQL, and strong SQL implementations. We formed every assignment of four different issuance IDs to the four uses allowed by the guarded candidates. The union of feasible assignments gives possible pairs. An issuance shared by every feasible assignment for a use gives a conditional, forced pair. An infeasible batch has no forced pairs. This calculation depends on the coverage and distinct-parent premises. A forced pair can arise from elimination alone and has a different evidentiary basis from a locally verified identifier match.

We loaded signed-leaf scoring labels after computing every prediction. The 96 masks are repeated views of the same 24 observed uses. No field error rate or confidence interval follows from mask counts. The preexisting source projection places all events in one common time cell and uses identity evidence selected from records for this workload. We retained that choice so that the additional constraint is the difference under evaluation.

With one missing export row, the three fully identified uses exhaust the other three issuances. The incomplete issuance then has a unique place under the batch constraint. With two missing rows, either permutation of their two uses is feasible. For this workload, with *m* missing rows the guarded local method retains (4 − *m*) + 4*m* pairs, and the conditional comparator retains (4 − *m*) + *m*². These counts follow from the observed complete keys on every retained CA row and from the missing rows' compatibility with all uses.

The certificate-reuse control changes identity fields of one authentication to those of a different authentication with all CA rows present. We tested the 12 ordered substitutions in each batch and scored the substituted use against the donor's certificate link. This is a constructed control for violating the distinct-parent premise. Source authentication records retain their individual identities. A real investigator could check for repeated fingerprints or group uses by certificate before applying a distinct-certificate constraint. The recorded-positive experiment here compares an enforced use-level constraint with local linkage.

We also tested whether the original issuance was present among the observed candidates. For each of the four possible single-row omissions per batch, we replaced the corresponding issuer-scoped issuance event with a constructed unrelated event having a distinct request ID and record ID. The replacement carries no certificate key, and its request has no bridge. All four distinct use identities and the three other complete issuances remain observable. The observed issuance count still equals the authentication count. A replacement receives index 4, so an assignment to it cannot score as an assignment to the absent issuance. Scoring uses the original signed-leaf labels, which stay withheld from inference. All 24 constructed batches admit a unique one-to-one assignment. The assignment falsely attributes the use of the absent certificate to the unrelated issuance in every batch. The strong join resolves three correct links per batch, and the guarded rule makes no definite links. This constructed control varies coverage at fixed observed cardinality. Its 24 substitutions provide no estimate of how often an actual collection would omit an issuance.

## Reproduction

Run the anonymized recount with Python 3 from this directory.

```bash
python3 check.py
```

To regenerate the anonymized decisions from the evidence directory, use the project checkout with its cryptography dependency. From the project root run the following commands.

```bash
study=manuscript/reviews/2026-11-29/capture_replay/closed_batch
.venv/bin/python "$study/replay.py" manuscript/release/2026-11-14/public_live /tmp/certgraph-closed-batch.json
python3 "$study/check.py" /tmp/certgraph-closed-batch.json
cmp "$study/decisions.json" /tmp/certgraph-closed-batch.json
```

`decisions.json` records the SHA-256 of the release manifest, per-batch counts of distinct identity keys, independent scoring labels, and method outputs for each mask and control. Authentication rows and issuance columns are each numbered 0 to 3 by their own sorted record IDs within the batch. `omitted` gives the issuance indices whose export rows were removed. Each entry's `candidates` lists the issuance indices for each authentication, and `chosen` gives the definite issuance or null for each use. `target` and `donor` are authentication indices. The original signed-record truth is indexed by authentication in `verified_truth`. The reuse control changes the target's label to the donor's for scoring. The standalone recount independently enumerates feasible assignments from guarded candidates and verifies every mask and substitution.

`coverage_controls` stores the absent original issuance index and the distinct synthetic decoy index alongside each method's predictions. The scorer retains all four original labels even though one of their issuances is absent from the presented evidence.

## Can per-use elimination recover the same links?

For each authentication, use its strong matches when any exist. Otherwise keep its guarded compatible candidates. Choose a definite link if this set is a singleton. The comparison uses the saved conflict-free identity projections. A singleton inferred by exclusion requires a captured true parent and trustworthy exclusion fields. The positive-match branch also assumes that a certificate identifies its corresponding issuance record. The fallback can be scored without enumerating any assignments or consulting another use.

```sh
python local_exclusion.py > reproduced-local.json
cmp reproduced-local.json local_exclusion.json
```

The candidate sets and choices equal the joint assignments on 384/384 use decisions in the 96 masks. The two methods also agree on the 24 wrong substitute links in the constructed missing-parent controls. In the repeat-use controls the per-use rule recovers all 288 links, while an assignment requiring distinct parents is infeasible. This agreement depends on the tested candidate graphs. Forced assignments in other graphs can depend on constraints shared across uses.
