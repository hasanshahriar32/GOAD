# CertGraph submission files

The focused article is the recommended research manuscript for Computers & Security. The complete edition develops the same study with additional theory, learning and remediation experiments. Select one edition for journal submission.

| Purpose | File |
| --- | --- |
| Read or review the focused paper | [Focused PDF](../certificate_lineage.pdf) |
| Edit the focused paper | [Word](../certificate_lineage.docx) or [compilable LaTeX source](CertGraph_Certificate_Lineage_Source.zip) |
| Reproduce the principal findings | [Reviewer supplement](CertGraph_Capture_Replay.zip) |
| Prepare the editor-facing materials | [Title page draft](title_page_draft.txt), [cover letter](cover_letter.txt), [highlights](highlights.txt) and [author declarations draft](declarations.txt) |
| Consult the complete study | [Complete PDF](../main.pdf), [Word](../main.docx) and [LaTeX source](CertGraph_IEEE_Professor_Revision.zip) |

The current research bibliography uses publications from 2022 onward. The public data citation credits the original LANL releases from 2015 and 2017 and identifies the 2026 mirror. The focused edition cites 11 journal articles among 18 references. The complete edition cites 21 among 35 and has one standalone conference citation. Both editions cite two journal supplement articles linked to conferences. Each source ZIP contains its own `main.tex` and build script. The manuscript PDFs are the LaTeX layout references. Word pagination varies by renderer. [Word previews](../docx/README.md)

Extract the reviewer supplement and run this command from its root with Python 3.10 or later.

```sh
python3 manuscript/reviews/2026-12-01/verify_replay.py
```

This checks the included decision records, masks, native serial comparison, [client receipt and original-window results](../reviews/2026-12-20/receipt_check/README.md), repeat-use comparisons and aggregate source counts offline. Re-extracting the new evidence requires the retained laboratory captures. The reviewer archive also includes the public receipt and clock comparisons, the reverse fingerprint check, all 16 paired ticket counts and two independent parsing checks. The [public data reproduction guide](../reviews/2026-12-20/public_sources/README.md) explains the separate raw-data checks. Regenerating the underlying certificate labels requires authorized access to the selected evidence. The supplement README gives that procedure. The [independent-site packet](CertGraph_Independent_Validation.zip) contains a local feasibility screen, blank forms and staged per-use and batch scorers. See the [field study plan](../reviews/2026-12-20/FIELD_STUDY_PLAN.md), [one-page partner invitation](../reviews/2026-12-20/PARTNER_BRIEF.pdf) and [collection audit](../reviews/2026-12-20/DATASET_SCREEN.md). No external study cases are enrolled. Keep the recruitment materials separate from the journal manuscript.

## Journal-specific checks

The [Computers & Security author guide](https://www.sciencedirect.com/journal/computers-and-security/publish/guide-for-authors) was checked on 20 December 2026. It specifies single-anonymized review. The anonymous versions here remain working copies. Provide a confirmed title page and corresponding-author details with the submission. Resolve the first author's name discrepancy, the two missing affiliations, the postal addresses and the author order first. Confirm CRediT roles, interests, originality, exclusivity, tool use and all authors' approval. The preparation statement belongs before the references after author review. Check any applicable figure disclosures separately.

The scope excludes significant AI or machine-learning components and cryptology as a principal subject. The focused paper addresses forensic attribution. Keep the learning, graph interdiction and legacy studies in the technical record. Do not upload both versions as parallel papers.

- Submit editable LaTeX source for this two-column layout. Word submission files must use one column. The editable two-column Word versions here are working copies.
- The abstract limit is 250 words and the keyword range is 5–10. The optional highlights file now contains five statements under 85 characters each. Submit the statements as separate bullet points.
- The guide permits a consistent reference format on first submission. It describes an author–year house style. Supply the original editable figures, captions and supplement files as the portal requests.
- Under the journal's Option C data instructions, supply the repository link at submission and explain any restriction that prevents sharing. The DOI identifies version 0.2.0. The December diagnostics belong to the separate replay supplement. Do not imply that the earlier archive includes them.

## Evidence distribution and access

Use the [December review](../reviews/2026-12-19/REFEREE_REPORT.md) and [verification log](../reviews/2026-12-19/EVIDENCE_AUDIT.md). The [Zenodo deposit](https://doi.org/10.5281/zenodo.24221331) lists restricted files. The study repository also tracks the selected records and original capture files. An unauthenticated check retrieved the selected evidence manifest from the reviewed Git commit. Confirm which materials are approved for public distribution before directing reviewers to a case tree. If the repository is meant to be private, review its history and copies with its owner. Changing the deposit cannot restrict existing copies elsewhere.

The replay ZIP contains the code, scored decision records, synthetic predictions and equality patterns needed for the checks. It omits original case files and the full raw log collection. The selected 72-case subtree is identified by manifest digest in its README. Test the intended reviewer route from a clean session and document what requires mediation. Avoid putting credentials or access tokens in any submission file.
