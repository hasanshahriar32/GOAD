# Certificate lineage under incomplete capture

This exploratory analysis reuses public evidence from the 24 successful certificate uses in the six transfer-workload batches, with one forest and four certificate cases per batch. Pool the four public case records in each batch and deduplicate the selected audit events by computer and record ID. Use only the CA-side issuance event (4887), the CA database row, and the KDC event (4768) at inference. The CA row enriches an issuance matched on issuer scope and request ID. Use only the recorded identity fields and successful certificate authentication outcome. Set all time intervals to [0,0] to isolate identity and leave out template and account identity fields.

Run the current reference, guarded SQL, and strong conjunctive SQL on identical inputs within each batch and condition:

1. Full selected evidence.
2. Remove the first CA row in numeric request order in each batch, retaining all issuance audit events. Compare both this snapshot and the full one to measure the change upon backfill.
3. Remove all CA rows.
4. Remove the issuance audit event for the first numeric request while retaining its CA row.
5. Remove the KDC certificate fingerprint while retaining issuer and serial.
6. Remove the KDC certificate serial while retaining issuer and fingerprint.
7. Remove both KDC identifiers while retaining the issuer.

Compute predictions before reading public certificate bytes for scoring. Use the existing public evidence verifier to validate the signed requests, public certificates and captured outcomes. For each batch, map the leaf certificate bytes to the public CA row on serial plus SHA-1 fingerprint, to the CA issuance audit record on request ID, and to the successful certificate KDC record on issuer, serial and fingerprint. Require a one-to-one mapping across the four cases in each batch. Stop on a coverage mismatch, an ambiguous scoring label, or a discrepancy between reference and guarded SQL over status, selected issuance and candidate set.

For each condition report correctly resolved, wrongly resolved, unresolved and true issuance retained, with a denominator of 24 for each method. Compare paired partial-export and complete-export outcomes, and retain per-case decisions with batch identifiers. The perturbations are deliberate, the methods share the same evidence within each condition, and the batch is the natural grouping. This is a sensitivity analysis on selected records from one forest. It does not measure naturally missing records, real backfill times, investigator effort or population performance.
