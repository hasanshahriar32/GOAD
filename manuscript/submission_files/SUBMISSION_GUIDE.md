# CertGraph submission files

The six-page article is the recommended research manuscript for Computers & Security. The 23-page edition develops the same study with additional theory, learning and remediation experiments. Select one edition for journal submission.

| Purpose | File |
| --- | --- |
| Read or review the focused paper | [Focused PDF](../certificate_lineage.pdf) |
| Edit the focused paper | [Word](../certificate_lineage.docx) or [compilable LaTeX source](CertGraph_Certificate_Lineage_Source.zip) |
| Reproduce the principal findings | [Reviewer supplement](CertGraph_Capture_Replay.zip) |
| Prepare the editor-facing materials | [Title page draft](title_page_draft.txt), [cover letter](cover_letter.txt), [highlights](highlights.txt) and [author declarations draft](declarations.txt) |
| Consult the complete study | [Complete PDF](../main.pdf), [Word](../main.docx) and [LaTeX source](CertGraph_IEEE_Professor_Revision.zip) |

The current bibliography uses publications from 2022 onward. The focused edition cites ten journal articles among 15 references. The complete edition cites 20 among 32 and has one standalone conference citation. Each source ZIP contains its own `main.tex` and build script. The manuscript PDFs are the LaTeX layout references. Word pagination varies by renderer. [Word previews](../docx/README.md)

Extract the reviewer supplement and run this command from its root with Python 3.10 or later.

```sh
python3 manuscript/reviews/2026-12-01/verify_replay.py
```

This checks the included decision records, masks and control totals offline. Regenerating the underlying certificate labels requires authorized access to the selected evidence. The supplement README gives that procedure. The [independent-site packet](CertGraph_Independent_Validation.zip) contains the intake protocol and an empty field roster.

Keep the named title page and author declarations separate from the anonymous review manuscript. Before upload, resolve the first-author name discrepancy noted in the title page draft and confirm affiliations, contributions, conflicts, exclusive submission, applicable publisher declarations and reviewer access to restricted evidence. The journal-specific author guide could not be retrieved during this check. Confirm the current article type and file requirements in the submission portal. [Journal author guide](https://www.sciencedirect.com/journal/computers-and-security/publish/guide-for-authors) [Readiness assessment](../reviews/2026-12-01/Q1_READINESS.md)
