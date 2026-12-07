# Independent certificate-lineage study

This packet is for investigators or custodians with access to previously collected CA and KDC records. The study asks which issuance can be justified when an authentication is first investigated, and whether later evidence changes that judgment. Your site can run the comparison offline using Python 3.10 or newer and the standard library. No GOAD checkout, Windows VM, connection to a live CA or access to the authors' restricted archive is required.

1. Unpack this ZIP into an empty working directory. Run `sha256sum -c SHA256SUMS` at its root. The blank inputs contain zero external cases. The self-test uses fictional records.
2. Change to `manuscript/reviews/2026-11-29/independent_validation` and run `python3 -m unittest -v test_adjudicate.py`. Read `PROTOCOL.md` before selecting cases or viewing any method outputs.
3. Record the site, selection interval, candidate lookback, clock bounds, stage cutoffs and custody arrangements locally. For each eligible use, retain a stable site-specific target key and include uncertain cases in the screening roster. Record the reason when a screened case is excluded or follow-up is unavailable.
4. Use separate evidence custodians and support adjudicators as described in the protocol. The physical answer may remain unknown. A permissible known answer can be outside the observed issuance pool. Freeze judgments using independently retained receipts before merging them with predictions.
5. The resulting score contains stage, site and block denominators. An empty follow-up denominator is reported as unavailable. This is a retrospective method evaluation. Measuring investigative time would require observations from investigators.

For a four-use joint comparison, the protocol describes a separate batch assessment. Use `batch_review.csv` to record independent judgments about inventory coverage, distinct certificate uses and the accuracy of CA associations at each stage. The sheet is blank.

The raw records, custody mapping, signed receipts and private labels can remain with the contributing site. Decide separately which aggregate results the site is authorized to share. This packet has no upload or telemetry function.
