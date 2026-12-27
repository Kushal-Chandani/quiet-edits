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

*Still open: whether to code the extended set now or after the core set.*

## Reminder

`.gitignore` excludes `/site`, a leftover from the Python template. Remove that line before building the website in Phase 7.
