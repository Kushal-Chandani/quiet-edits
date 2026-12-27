# Data files

## companies.csv: one row per company checked

| `status` | Meaning |
|---|---|
| `compared` | Two or more versions, listed in `pairs.csv` |
| `one_version` | Only one version found |
| `guideline_for_others` | Published advice for developers in general, not commitments about itself |
| `other_document` | Published something related, such as an ethics report |
| `not_public` | Reported to have a framework that is not published |
| `not_found` | We did not find one. This does not prove that none exists |

`notes` says how thorough the check was. `checked_on` matters because this changes quickly.

## pairs.csv: one row per comparison

`from_document` and `to_document` are ids from `manifest.csv`. `set` is `core` for the original three comparisons and `extended` for the rest.

## manifest.csv: one row per framework file

| Column | Meaning |
|---|---|
| `id` | Short name used across the project |
| `company`, `document`, `version` | What the file is |
| `use` | `coded`: the file we study. `variant`: another file published under the same version name. `baseline`: an only version, kept for future comparisons |
| `publication_date`, `date_source` | The date, and where it comes from. `2026-02` means only the month is known |
| `source_url` | The company's link. It may now serve a different file |
| `archive_url` | Internet Archive copy with the same contents as our file |
| `retrieval_date` | When we downloaded it |
| `sha256` | Fingerprint of the file, after unpacking if the archive compressed it. Any change to the file changes it |
| `file_name` | Name in your local `raw/` folder |
| `announcement_url` | Announcement post, or `NOT_FOUND`, or `UNVERIFIED` if we have not checked |
| `notes` | Anything a reader should know |

## accounts.csv: one row per company account of a version

An account is a place where the company describes a version.

| Column | Meaning |
|---|---|
| `document_id` | The matching `id` in `manifest.csv` |
| `account_type` | `announcement_post`, `version_page` or `in_document_changelog` |
| `status` | `found`, `not_found` or `unverified`. `notes` says where we looked |
| `location` | Where to look on the page or in the PDF |

The other columns work as in `manifest.csv`. A changelog inside a PDF has the same file and hash as that PDF. For web pages, the hash belongs to the archive copy, because live pages change often.

## commitments.csv: one row per proposed commitment

Proposed by AI from a full reading of each document. A person may remove or add rows.

| Column | Meaning |
|---|---|
| `commitment_id` | Short name, such as `gdm2-12`: the twelfth in DeepMind v2.0 |
| `document_id`, `page`, `section` | Where it is. `page` is the page of the PDF file, not the printed number |
| `topic` | Neutral description of the subject |
| `sentence_ids` | The exact sentences, numbered by `quiet_edits.extract` |
| `also_at` | Other places where the document says the same thing |
| `excerpt` | At most 25 words, copied from those sentences |
| `doubt` | Why it may not count as a commitment. Empty if there is no doubt |

Raised footnote numbers appear as ¹²³ in excerpts.

## matches.csv: one row per proposed match

| Column | Meaning |
|---|---|
| `match_id`, `pair_id` | The match and its comparison |
| `from_commitments` | Earlier commitment. Empty if nothing similar was found in the earlier version |
| `to_commitments` | Later commitment or commitments. Empty if nothing similar was found in the later version |
| `confidence` | `sure`, or `check` if it was still uncertain after the AI's second reading |
| `reason` | Why they were matched, or what is uncertain. It describes the match, not a finding |
| `compare_with` | Other sentences worth reading before deciding. They are in the later document, or in the earlier one if `from_commitments` is empty |
| `decision` | **Person only.** `agree`, `change` or `not a commitment` |
| `corrected_to` | **Person only.** For `change`: the right id or ids, or `none` |
| `checked_by`, `checked_on`, `notes` | **Person only** |

A match is not a finding. An empty side means only that no partner was proposed.

Numbers missing from `match_id` belong to matches that the second reading merged into others.

## ai_review.csv: the AI's second reading

The same AI that proposed the matches read them all again. This is not an independent check, and it does not replace a person's review.

| Column | Meaning |
|---|---|
| `match_id`, `pair_id` | The match and its comparison |
| `result` | `kept`, `changed` (other partners), `merged` (now part of another match) or `added` |
| `to_before`, `to_after` | The later commitments before and after the reading |
| `reason` | Why |
| `reviewed_by`, `reviewed_on` | The AI model and the date |

## text_fixes.csv: corrections to extracted text

The OpenAI Beta PDF stores the last character before some list items in a way that text tools cannot read. Each row gives the page, the line ending as extracted, and the ending as it appears on the page.
