# Source lists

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
