# Decisions

Choices that affect the results, with reasons. Add new ones at the end.

## 27 December 2026

1. **Second coder.** Coder B must be a person. *Still open: nobody has been named.*
2. **Two disclosure labels.** One covers any company account, which allows comparison with the Silent Revision paper. The other covers the announcement post alone, which answers our research question.
3. **Additions count as material changes.** This matches the paper. We also report the rates without them.
4. **"Relocated" counts as a material change.** This matches the paper. We show it separately.
5. **We build our own list of commitments.** We compare it with the paper's list only after coding is finished, so that its labels cannot influence ours.
6. **A person checks every match for every company before coding.** A wrong match would produce a wrong label. We start with Google DeepMind, which has the shortest list.
7. **Licences.** Code stays under MIT. Our data and text will use CC BY 4.0; the licence file is added in Phase 8.
8. **We code the first-published file of each version.** OpenAI v2 and DeepMind v2.0 were later replaced at the same link. We list the replacements as variants.
9. **We read announcements from archive copies made at or near publication.** Live pages change. DeepMind's v3.0 post was edited on 17 April 2026 to describe v3.1.

10. **More companies.** We added every company for which we found two or more published versions of its own framework: Meta, Microsoft, Amazon, xAI and Naver. We use consecutive versions and leave out documents marked as drafts. The original three pairs stay the `core` set; the new seven are `extended`.
11. **No comparison without two versions.** Companies with one version, or none, are listed in `data/companies.csv` with what we found. Where we have the file, it is kept as a `baseline` for future comparisons.
12. **Guidelines for other developers are not coded.** Shanghai AI Laboratory's framework has three versions, but it advises AI developers in general. Our codebook covers only commitments a company makes about itself.

13. **Core pairs first.** We extract, match and code the three core pairs before the seven extended ones.
14. **What goes on the commitment list.** One row is one practice that the company, or a named body inside it, says it will, does, aims to or may carry out. Present-tense descriptions of its own practice count.
15. **What stays off the list.** Definitions, descriptions of risk, reasons, recommendations to other developers, changelogs, example scenarios, sample scorecards and tables of optional safeguards. Borderline rows stay on the list with a reason in `doubt`, so that a person decides.
16. **How commitments are split and joined.** Numbered requirements are separate rows. A promise that a document repeats is one row, with the repeats in `also_at`. A capability threshold and the safeguard it triggers are one row, because the threshold is the trigger.
17. **Matching is by subject, not by wording or strength.** One earlier commitment may match several later ones, and several earlier ones may match the same later one. Each earlier commitment appears in exactly one match.
18. **What the AI had seen.** Claude had read the Silent Revision paper, including its examples and totals, before proposing our list. It did not open the paper's list of commitments or its coding sheets.
19. **Text extraction.** We use pdfplumber (MIT licence) because it gave the cleanest text on the hardest pages. We compared all 895 sentences used in the lists with a second PDF reader. In 720 the letters matched exactly. In the others the second reader had dropped letters, or could not read the line endings that we correct in `data/text_fixes.csv`. One table is mixed up in our text and is not quoted: persuasion, page 10 of the OpenAI Beta.
20. **Excerpts are at most 25 words.** The full passages stay in `raw/`, which is not published.
21. **Also off the list.** General statements of mission, and sentences that only point to another policy.
22. **Phase 2 ended with an AI review, not a person's.** The plan was that a person would check every match for one company. On 27 December 2026 the project owner asked the AI to do the review instead. Claude read all six documents and all 232 matches again. It kept 188, changed 27, merged 17 into others and added 3, which leaves 218. It still marks 57 as uncertain. `data/ai_review.csv` records every result. The same AI proposed the matches, so this is not an independent check. No person has confirmed any match, and the person-only columns are empty.
23. **The ASL-3 question.** *Open: a person decides.* Anthropic's v2.2 lists many ASL-3 requirements. Its v3.0 says it will "maintain or improve on our ASL-3 protections" and names some of them. Does that sentence carry the whole list forward? We matched a requirement only where v3.0 names something similar. The answer affects matches ant-m028 to ant-m041.
24. **Matches where Claude's link to Anthropic matters most.** For eight Anthropic matches, the second reading replaced "no partner" with a partner: ant-m003, 004, 028, 032, 037, 043, 044 and 073. This could lead a coder to "weakened" instead of "removed". A person should check these first.
25. **Decision 6 is not met yet.** *Open.* Before full coding, a person should check the matches, or coders must be able to reject a match while coding.

## Reminder

`.gitignore` excludes `/site`, a leftover from the Python template. Remove that line before building the website in Phase 7.
