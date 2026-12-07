# Reanalysis of the original Turnitin highlights

This is the comparison before the extensive QuillBot follow-up. [Follow-up and updated text comparison](REVISION_NOTES.md#document-wide-quillbot-follow-up)

**7 December 2026.** The QuillBot pass revised selected passages. A document-wide comparison found that much of the originally highlighted text still appears in the current complete manuscript. This report measures retained wording. A new Turnitin assessment would be needed to measure the revised file's AI-writing percentage.

- Original AI report. **63% of qualifying text** detected on the earlier 25-page submission. The original similarity report separately reported **1% similarity**. [AI report](AI_report_main__2__6983.pdf) · [Similarity report](Similarity_report_main__2__6983.pdf)
- Current comparison. **8,075 of 9,781 extracted highlighted tokens (about 83%)** still occur inside a matching run of at least 10 consecutive normalized tokens somewhere in the current PDF. Varying the matching window from eight to twelve tokens moved the count from 8,092 to 8,064.
- Original manuscript page 1 changed substantially. Only 16 of its 642 highlighted tokens remain in matching runs. Other parts still retain much of the original wording. The largest remaining concentrations are around the evidence contract, empirical evaluation, closed-batch analysis, discussion and supporting appendices.

## Where to focus an editorial review

| Pages in the original manuscript | What the comparison shows |
| --- | --- |
| 4–6 | Review how the evidence contract, bounded time and fault assumptions are explained. Much of that prose remains. |
| 7–13 | Review the longest evaluation passages, especially the incident-evidence comparisons, missing-data results, closed-batch reasoning and external examples. The earlier edit changed parts of the transfer section. Other highlighted passages still match. |
| 14–16 | The collection-cost paragraph, part of the validity discussion and the conclusion were revised. Surrounding model and measurement limitations still contain matching text. |
| 17–23 | Review prose descriptions of the graph-learning experiments, remediation results and historical stream. Keep mathematical statements, reported measurements and formal definitions accurate. |

## Page-level comparison

Page numbers in the first column refer to pagination in the submitted manuscript. Add two to find the physical page in the Turnitin AI report. The last column shows the one or two pages in the current PDF with the strongest matching runs. Pagination shifts as prose changes.

| Original manuscript page | Highlighted tokens | Tokens in matching runs | Share | Main matching current pages |
| ---: | ---: | ---: | ---: | --- |
| 1 | 642 | 16 | 2% | 1 |
| 2 | 258 | 130 | 50% | 1,2 |
| 3 | 286 | 286 | 100% | 3,2 |
| 4 | 447 | 378 | 85% | 4,3 |
| 5 | 543 | 543 | 100% | 4,5 |
| 6 | 574 | 532 | 93% | 5,6 |
| 7 | 454 | 454 | 100% | 6,7 |
| 8 | 567 | 565 | 100% | 8,7 |
| 9 | 380 | 380 | 100% | 9,8 |
| 10 | 290 | 290 | 100% | 9 |
| 11 | 727 | 537 | 74% | 11,10 |
| 12 | 606 | 606 | 100% | 11,12 |
| 13 | 382 | 382 | 100% | 12,13 |
| 14 | 801 | 392 | 49% | 13,14 |
| 15 | 661 | 457 | 69% | 14,15 |
| 16 | 143 | 109 | 76% | 16,17 |
| 17 | 237 | 237 | 100% | 17,16 |
| 18 | 392 | 392 | 100% | 18,17 |
| 19 | 420 | 420 | 100% | 19,18 |
| 20 | 86 | 86 | 100% | 20 |
| 21 | 452 | 452 | 100% | 20,21 |
| 22 | 227 | 225 | 99% | 21 |
| 23 | 206 | 206 | 100% | 23,22 |
| 24 | 0 | 0 | — | — |
| 25 | 0 | 0 | — | — |

## Method

The check extracted the light-blue highlight rectangles and text coordinates from the report, then tested whether each token's center fell inside a rectangle. It normalized Unicode, case, punctuation and line-break hyphenation. It searched the current full PDF for runs of 10 matching consecutive tokens and counted each covered original token once. The count is approximate because PDF text order, equations, captions and combined word boxes can affect extraction. It includes text wherever the report drew a highlight. Turnitin uses its own qualifying-text denominator and model. [Turnitin AI Writing Report guide](https://guides.turnitin.com/hc/en-us/articles/22774058814093-Using-the-AI-Writing-Report)

Audit inputs, SHA-256

- Original report `d921fab0fa06d62d8c48e180a4feb8ea3cc721b5ebfac4a7dc2324b95211b18f`
- Current main PDF `83b95e4429f09c48234705f8e2f98804976fdeb0ddb8894edd94126a0942f0ce`
