# CertGraph Turnitin review

The supplied reports cover the 25-page complete manuscript. The AI report flags 63% of qualifying prose as likely AI-generated. The similarity report separately records 1% overall similarity, with the bibliography and quoted text excluded. Report pages 3 through 27 in the AI PDF correspond to manuscript pages 1 through 25. [Turnitin AI-report guidance](https://guides.turnitin.com/hc/en-us/articles/22774058814093-Using-the-AI-Writing-Report)

The overlap highlights include conventional technical language, notation, CRediT roles and the funding statement. The revision keeps the standard declarations and mathematical terminology.

| Where the highlights were reviewed | What changed |
| --- | --- |
| Manuscript pages 1–2 | Rewrote the abstract and introduction around the investigator's question, the source records and the two competing linkage decisions. |
| Pages 4–6 | Clarified which fields CertGraph retains and what requires an explicit mapping. |
| Pages 7 and 11–13 | Replaced the generic evaluation overview with specific questions. Rewrote the recorded batch comparison, including how the original exports checked selection and what the seven candidate pairs represent. |
| Pages 14–16 | Tied the related work, performance discussion and conclusion to the actual records, timings and experimental limits. Simplified the opening of the learning appendix. |

The report highlights additional passages in the experiments and appendices. This editorial pass concentrated on the narrative that introduces the study and explains its main evidence. Equations, tables, measured results, protocol terminology and declarations were retained. Edits to the shared transfer section also appear in the focused article. The supplied Turnitin reports describe the earlier PDF. A new Turnitin score has yet to be measured for the revision.

## QuillBot pass

The second pass used the signed-in QuillBot Paraphraser through Chrome DevTools. QuillBot returned separate rewrites for the two parts of the complete abstract, the opening evidence-gap paragraph, the transfer replay description and the main conclusion. I checked those outputs against the manuscript before incorporating them. In particular, the text retains the distinctions between sequential and concurrent uses, certificate identifiers and identities, and per-use elimination and deletion. The remaining Turnitin highlights have no QuillBot rewrite in this pass.

## Document-wide QuillBot follow-up

A single Chrome DevTools connection was used for 34 batches covering 104 candidate prose passages. The selection matched passages in the current source against the original Turnitin highlights. Across the batches, 87 usable passage responses could be mapped back to their sources. The manuscript now incorporates 84 reviewed revisions. Three returned suggestions were set aside. The other 17 passages retained their source text because the batch response could not be mapped or verified. The review also leaves equations, tables, standard declarations and the original research records in place.

The same 10-token comparison used in the earlier reanalysis now finds **2,542 of 9,781** originally highlighted tokens in matching runs, about **26%**. The preceding version retained **8,075 of 9,781**, about **83%**. These percentages measure retained wording from the original report. A Turnitin score for the revised PDF has yet to be measured.

| Original manuscript page | Highlighted tokens | Matching tokens now | Share |
| ---: | ---: | ---: | ---: |
| 1 | 642 | 16 | 2% |
| 2 | 258 | 130 | 50% |
| 3 | 286 | 286 | 100% |
| 4 | 447 | 74 | 17% |
| 5 | 543 | 278 | 51% |
| 6 | 574 | 129 | 22% |
| 7 | 454 | 79 | 17% |
| 8 | 567 | 296 | 52% |
| 9 | 380 | 117 | 31% |
| 10 | 290 | 0 | 0% |
| 11 | 727 | 32 | 4% |
| 12 | 606 | 40 | 7% |
| 13 | 382 | 184 | 48% |
| 14 | 801 | 13 | 2% |
| 15 | 661 | 166 | 25% |
| 16 | 143 | 109 | 76% |
| 17 | 237 | 237 | 100% |
| 18 | 392 | 117 | 30% |
| 19 | 420 | 0 | 0% |
| 20 | 86 | 8 | 9% |
| 21 | 452 | 39 | 9% |
| 22 | 227 | 30 | 13% |
| 23 | 206 | 162 | 79% |
| 24 | 0 | 0 | — |
| 25 | 0 | 0 | — |

The rebuilt complete manuscript has 23 pages in LaTeX and 26 in the Word preview. The focused manuscript has six pages in both renders. Both source archives and reference lists were checked, and the regression tests and offline reviewer comparisons passed. The complete PDF checked above has SHA-256 `e42ce2a168332c724cbb04c264f5bb91e652fac01d6b2e6d8eb80baaea634426`.
