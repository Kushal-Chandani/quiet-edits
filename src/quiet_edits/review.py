"""Build pages for reviewing matches, and save a person's decisions.

Build:  python -m quiet_edits.review
Save:   python -m quiet_edits.review path/to/review-gdm-v2.0-v3.0.csv

The pages go to raw/review/. They show full passages, so do not publish them.
"""

import csv
import os
import re
import sys
from html import escape
from pathlib import Path
from string import Template

from quiet_edits.matches import (
    HUMAN_COLUMNS, MATCH_COLUMNS, check_matches, count_reviewed, load_all, split_ids,
)
from quiet_edits.sources import DATA, RAW, read_csv

REVIEW = RAW / "review"
PAGE = Path(__file__).with_name("review.html")
PROMISE = re.compile(
    r"\b(?:we (?:will|may|must|aim|intend|commit|plan|conduct|seek|expect|require|do not|won’t)"
    r"|we’ll|are committed|should|must|shall|will be)\b", re.IGNORECASE)


def show_sentences(ids, text):
    """Return sentences as HTML, each with its page and number."""
    return "".join(
        f'<p><span class="id">page {escape(text[i]["page"])}, {i}</span><br>'
        f'{escape(text[i]["text"])}</p>' for i in ids)


def show_side(ids, commitments, texts, title):
    """Return one side of a match as HTML."""
    parts = [f"<h3>{escape(title)}</h3>"]
    if not ids:
        parts.append("<p><strong>No partner found.</strong></p>")
    for commitment_id in ids:
        row = commitments[commitment_id]
        text = texts[row["document_id"]]
        parts.append(f'<h4>{escape(row["topic"])} <span class="id">{commitment_id}</span></h4>')
        if row["doubt"]:
            parts.append(f'<p class="doubt">Is it a commitment? {escape(row["doubt"])}</p>')
        parts.append(show_sentences(split_ids(row["sentence_ids"]), text))
        if row["also_at"]:
            parts.append("<details><summary>Also said here</summary>"
                         + show_sentences(split_ids(row["also_at"]), text) + "</details>")
    return f'<section class="side">{"".join(parts)}</section>'


def show_match(row, pair, commitments, texts):
    """Return one match, with the form for the reviewer, as HTML."""
    name = row["match_id"]
    before, after = split_ids(row["from_commitments"]), split_ids(row["to_commitments"])
    other = pair["to_document"] if before else pair["from_document"]
    compare = ""
    if row["compare_with"]:
        compare = (f"<details open><summary>Also compare with these sentences in "
                   f"{escape(other)}</summary>"
                   + show_sentences(split_ids(row["compare_with"]), texts[other]) + "</details>")
    label = '<strong class="check">Please look closely</strong>' \
        if row["confidence"] == "check" else "Looks clear"
    choices = "".join(
        f'<label><input type="radio" name="{name}" value="{value}"'
        f'{" checked" if row["decision"].strip().lower() == value else ""}> {title}</label>'
        for value, title in (("agree", "Agree"), ("change", "Change"),
                             ("not a commitment", "Not a commitment")))
    return (
        f'<article id="{name}" data-match="{escape(row["from_commitments"])}&gt;'
        f'{escape(row["to_commitments"])}" data-date="{escape(row["checked_on"])}" '
        f'data-by="{escape(row["checked_by"])}">'
        f'<h2>{name}</h2><p>{label}. {escape(row["reason"])}</p><div class="sides">'
        + show_side(before, commitments, texts, f'Earlier: {pair["from_document"]}')
        + show_side(after, commitments, texts, f'Later: {pair["to_document"]}')
        + f"</div>{compare}<fieldset><legend>Your decision for {name}</legend>{choices}"
        f'<p><label>Right id, only for Change <input type="text" class="corrected" '
        f'value="{escape(row["corrected_to"])}"></label></p>'
        f'<p><label>Notes <input type="text" class="notes" '
        f'value="{escape(row["notes"])}"></label></p></fieldset></article>')


def unlisted_sentences(text, commitments, document_id):
    """Return ids of promise-like sentences that no commitment covers."""
    listed = set()
    for row in commitments.values():
        if row["document_id"] == document_id:
            listed.update(split_ids(row["sentence_ids"]) + split_ids(row["also_at"]))
    return [i for i, row in text.items() if i not in listed and PROMISE.search(row["text"])]


def build_page(pair, matches, commitments, texts):
    """Return the whole review page for one pair, uncertain matches first."""
    matches = sorted(matches, key=lambda row: row["confidence"] != "check")
    lists, unlisted = [], []
    for document_id in (pair["from_document"], pair["to_document"]):
        rows = [row for row in commitments.values() if row["document_id"] == document_id]
        items = "".join(f'<li><span class="id">{row["commitment_id"]}</span> '
                        f'{escape(row["topic"])} (page {row["page"]})</li>' for row in rows)
        lists.append(f"<details><summary>{escape(document_id)}</summary><ul>{items}</ul></details>")
        ids = unlisted_sentences(texts[document_id], commitments, document_id)
        unlisted.append(f"<details><summary>{escape(document_id)}: {len(ids)} sentences</summary>"
                        + show_sentences(ids, texts[document_id]) + "</details>")
    return Template(PAGE.read_text(encoding="utf-8")).substitute(
        pair_id=pair["pair_id"], lists="".join(lists), unlisted="".join(unlisted),
        matches="".join(show_match(row, pair, commitments, texts) for row in matches))


def merge(matches, reviewed):
    """Copy a person's decisions into the match list. Return (new rows, problems)."""
    decisions = {row["match_id"]: row for row in reviewed}
    known = {row["match_id"] for row in matches}
    problems = [f"{name}: no such match" for name in decisions if name not in known]
    if len(decisions) != len(reviewed):
        problems.append("a match appears twice in the review file")
    merged = []
    for row in matches:
        new = decisions.get(row["match_id"])
        if new and row["checked_by"].strip() not in ("", new["checked_by"].strip()):
            problems.append(f"{row['match_id']}: already reviewed by {row['checked_by']}")
        merged.append({**row, **{name: new[name].strip() for name in HUMAN_COLUMNS}}
                      if new else row)
    return merged, problems


def save_review(path, matches_path=DATA / "matches.csv"):
    """Add a downloaded review file to data/matches.csv. Return an exit code."""
    commitments, matches, pairs, texts = load_all()
    reviewed = read_csv(path, ["match_id", *HUMAN_COLUMNS])
    merged, problems = merge(matches, reviewed)
    problems = problems or check_matches(merged, commitments, pairs, texts)
    if problems:
        for problem in problems:
            print("PROBLEM:", problem)
        print("Nothing was saved.")
        return 1
    temporary = matches_path.with_suffix(".tmp")
    with open(temporary, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, MATCH_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(merged)
    os.replace(temporary, matches_path)
    print(f"Saved {len(reviewed)} decisions.")
    for pair_id, (done, total, _) in count_reviewed(merged).items():
        print(f"{pair_id}: {done} of {total} reviewed")
    return 0


def main(arguments=None):
    arguments = sys.argv[1:] if arguments is None else arguments
    try:
        if arguments:
            return save_review(Path(arguments[0]))
        commitments, matches, pairs, texts = load_all()
    except FileNotFoundError as error:
        print(f"Missing file: {error.filename}")
        print("If it is under raw/, run quiet_edits.fetch and then quiet_edits.extract.")
        return 1
    except ValueError as error:
        print("PROBLEM:", error)
        return 1
    by_id = {row["commitment_id"]: row for row in commitments}
    REVIEW.mkdir(parents=True, exist_ok=True)
    for pair in pairs:
        rows = [row for row in matches if row["pair_id"] == pair["pair_id"]]
        if rows:
            path = REVIEW / f"{pair['pair_id']}.html"
            path.write_text(build_page(pair, rows, by_id, texts), encoding="utf-8")
            print(f"{len(rows)} matches: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
