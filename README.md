# quiet-edits

Tracks how AI companies' safety commitments change between versions, and whether those changes were disclosed.

**Question:** when a company changes a safety commitment, could a person reading only its public announcement learn what changed, and in which direction?

**Status:** the sources are collected. For the three core comparisons, an AI has proposed commitments and matches and then read them all a second time. No person has confirmed them yet. Nothing has been coded, so there are no findings.

## What is covered

**Core comparisons**

| Company | Framework | From | To |
|---|---|---|---|
| OpenAI | Preparedness Framework | Beta (Dec 2023) | v2 (Apr 2025) |
| Google DeepMind | Frontier Safety Framework | v2.0 (Feb 2025) | v3.0 (Sep 2025) |
| Anthropic | Responsible Scaling Policy | v2.2 (May 2025) | v3.0 (Feb 2026) |

**Extended comparisons**

| Company | From | To |
|---|---|---|
| Meta | v1.1 (Feb 2025) | v2 (Apr 2026) |
| Meta | v2 (Apr 2026) | v2.1 (Oct 2026) |
| Microsoft | v1 (Feb 2025) | February 2026 |
| Amazon | February 2025 | September 2026 |
| xAI | August 2025 | December 2025 |
| xAI | December 2025 | June 2026 |
| Naver | 2024 | v2.0 (Jul 2026) |

[data/companies.csv](data/companies.csv) lists every company we checked, including DeepSeek, Alibaba, Tencent and others with nothing to compare yet. "Not found" means we did not find a framework. It does not prove that none exists.

These companies were chosen because their documents are public, so they cannot represent the whole industry.

## Check the sources yourself

You need Python 3.10 or later. Run these in the project folder:

```
python -m pip install -e ".[dev]"
python -m quiet_edits.fetch
python -m quiet_edits.verify
python -m pytest
```

- `fetch` downloads the documents into `raw/`. It keeps a file only if its contents are exactly the ones we used. Some archive copies are slow, so this can take several minutes.
- `verify` recomputes each file's SHA-256 hash (a fingerprint of its contents) and compares it with our lists.
- `pytest` tests the code. It needs no internet connection.

[data/README.md](data/README.md) explains the data files. The documents belong to the companies, so this repository stores links, hashes and short excerpts instead of copies.

## Check the matches

A match says "this commitment in the earlier version corresponds to that one in the later version". An AI proposed them and read them twice, but a person has not confirmed them. The AI is still unsure about 57 of the 218, and the page shows those first.

1. Run `python -m quiet_edits.extract`. It reads the PDFs and numbers every sentence, so `p07-s03` means PDF page 7, third sentence.
2. Run `python -m quiet_edits.review`. It writes one page per comparison into `raw/review/`.
3. Open a page in your browser, for example `raw/review/gdm-v2.0-v3.0.html`. Choose **Agree**, **Change** or **Not a commitment** for each match. The browser remembers your progress.
4. Click **Download my review**, then save it with `python -m quiet_edits.review "path/to/review-gdm-v2.0-v3.0.csv"`.
5. Run `python -m quiet_edits.matches`. It checks the lists and shows how many matches a person has reviewed.

The review pages contain long passages from the documents. Keep them on your computer.

## Prior work

This project builds on Louis Yiven Zhu's paper *Silent Revision*, which first measured eight of our ten comparisons. [CREDITS.md](CREDITS.md) lists what we reuse and how this project differs.

## Use of AI

Claude, an AI model made by Anthropic, helps write the code, collect sources, propose commitments and matches, and reread them. [data/ai_review.csv](data/ai_review.csv) records that second reading. Anthropic is one of the companies studied. Only people decide the final labels, and coders see no AI suggestions. Project decisions are recorded in [docs/DECISIONS.md](docs/DECISIONS.md).

## Licence

The code is under the [MIT licence](LICENSE). Company documents are not covered by it.
