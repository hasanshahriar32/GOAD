# CertGraph submission files

The focused article is the recommended research manuscript for Computers & Security. The complete edition develops the same study with additional theory, learning and remediation experiments. Select one edition for journal submission.

| Purpose | File |
| --- | --- |
| Read or review the focused paper | [Focused PDF](../certificate_lineage.pdf) |
| Edit the focused paper | [Word](../certificate_lineage.docx) or [compilable LaTeX source](CertGraph_Certificate_Lineage_Source.zip) |
| Reproduce the principal findings | [Reviewer supplement](CertGraph_Capture_Replay.zip) |
| Prepare the editor-facing materials | [Title page draft](title_page_draft.txt), [cover letter](cover_letter.txt), [highlights](highlights.txt) and [author declarations draft](declarations.txt) |
| Consult the complete study | [Complete PDF](../main.pdf), [Word](../main.docx) and [LaTeX source](CertGraph_IEEE_Professor_Revision.zip) |

The current bibliography uses publications from 2022 onward. The focused edition cites 11 journal articles among 16 references. The complete edition cites 21 among 33 and has one standalone conference citation. Both editions cite two journal supplement articles linked to conferences. Each source ZIP contains its own `main.tex` and build script. The manuscript PDFs are the LaTeX layout references. Word pagination varies by renderer. [Word previews](../docx/README.md)

Extract the reviewer supplement and run this command from its root with Python 3.10 or later.

```sh
python3 manuscript/reviews/2026-12-01/verify_replay.py
```

This checks the included decision records, masks and control totals offline. Regenerating the underlying certificate labels requires authorized access to the selected evidence. The supplement README gives that procedure. The [independent-site packet](CertGraph_Independent_Validation.zip) contains the intake protocol, an empty field roster and a separate batch-review sheet for joint assignment.

Keep the named title page and author declarations separate from the anonymous review manuscript. Before upload, resolve the first-author name discrepancy and missing affiliations noted in the title page draft. Confirm contributions, conflicts, exclusive submission and the manuscript-preparation declaration in the author draft. Place the confirmed statement before the bibliography in the submission file. The journal-specific author guide could not be retrieved during this check. Confirm the current article type and file requirements in the submission portal. [Journal author guide](https://www.sciencedirect.com/journal/computers-and-security/publish/guide-for-authors) [Readiness assessment](../reviews/2026-12-07/Q1_READINESS_REASSESSMENT.md)


## Access during review

Attach the anonymous capture-replay ZIP for an offline recount of the main comparisons. Keep the versioned evidence DOI in editor-facing materials while the review is anonymized. Ask the editor to designate a private route for the selected evidence if reviewers wish to regenerate the predictions or labels. The December 7 owner-side metadata check confirmed that the archive files are restricted. The deposit metadata names the authors. A Zenodo share link can grant access to restricted files, so verify the intended file scope and access in a signed-out session before sending one through the editor. Use an editor-approved file transfer of the selected evidence when only that subset is needed. [Zenodo sharing guidance](https://help.zenodo.org/docs/share/about/)

The selected evidence is the verified 72-case subtree identified in the replay README. Receivers can compare its listed manifest digest before running the reconstruction. The full original CA exports require separately authorized access. The offline replay path has been tested locally. Access outside the authors' environment remains to be confirmed with the editor.
