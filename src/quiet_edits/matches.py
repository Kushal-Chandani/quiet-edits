"""Check the commitment and match lists, and report what has been reviewed.

Run:  python -m quiet_edits.matches

The matches are suggestions. Only a person fills in the last five columns.
The AI's own second reading is kept apart, in data/ai_review.csv.
"""

import re
import sys

from quiet_edits.extract import COLUMNS as TEXT_COLUMNS
from quiet_edits.extract import TEXT
from quiet_edits.sources import DATA, load_lists, read_csv

COMMITMENT_COLUMNS = [
    "commitment_id", "document_id", "page", "section", "topic",
    "sentence_ids", "also_at", "excerpt", "doubt",
]
HUMAN_COLUMNS = ["decision", "corrected_to", "checked_by", "checked_on", "notes"]
MATCH_COLUMNS = [
    "match_id", "pair_id", "from_commitments", "to_commitments",
    "confidence", "reason", "compare_with", *HUMAN_COLUMNS,
]
AI_REVIEW_COLUMNS = [
    "match_id", "pair_id", "result", "to_before", "to_after", "reason",
    "reviewed_by", "reviewed_on",
]
AI_RESULTS = {"kept", "changed", "merged", "added"}
CONFIDENCE = {"sure", "check"}
DECISIONS = {"", "agree", "change", "not a commitment"}
MAX_WORDS = 25


def split_ids(value):
    """Turn "a;b" into ["a", "b"]."""
    return [part.strip() for part in value.split(";") if part.strip()]


def load_text(document_id, folder=TEXT):
    """Return {sentence_id: row} for one extracted document."""
    rows = read_csv(folder / f"{document_id}.csv", TEXT_COLUMNS)
    return {row["sentence_id"]: row for row in rows}


def full_text(sentence_ids, text):
    """Join the sentences of one commitment."""
    return " ".join(text[sentence_id]["text"] for sentence_id in sentence_ids)


def make_excerpt(passage, start=""):
    """Return at most MAX_WORDS words of the exact passage, from `start` if given."""
    if start:
        passage = passage[passage.index(start):]
    else:
        passage = re.sub(r"^(?:[●•○–]\s*|\d{1,2}\.\s+)", "", passage)
    words = passage.split()
    return " ".join(words[:MAX_WORDS]) + (" …" if len(words) > MAX_WORDS else "")


def check_commitments(commitments, texts):
    """Return problems with the commitment list."""
    problems, seen = [], set()
    for row in commitments:
        name = row["commitment_id"]
        if name in seen:
            problems.append(f"{name}: listed twice")
        seen.add(name)
        text = texts.get(row["document_id"])
        if text is None:
            problems.append(f"{name}: unknown document {row['document_id']}")
            continue
        ids = split_ids(row["sentence_ids"])
        unknown = [i for i in ids + split_ids(row["also_at"]) if i not in text]
        if unknown or not ids:
            problems.append(f"{name}: unknown or missing sentences {unknown}")
            continue
        if int(row["page"]) != int(text[ids[0]]["page"]):
            problems.append(f"{name}: page does not match its first sentence")
        excerpt = row["excerpt"].removesuffix(" …")
        if not excerpt or excerpt not in full_text(ids, text):
            problems.append(f"{name}: excerpt is not in the document")
        if len(excerpt.split()) > MAX_WORDS:
            problems.append(f"{name}: excerpt is longer than {MAX_WORDS} words")
    return problems


def check_matches(matches, commitments, pairs, texts):
    """Return problems with the match list."""
    problems, seen = [], set()
    document_of = {row["commitment_id"]: row["document_id"] for row in commitments}
    pairs = {pair["pair_id"]: pair for pair in pairs}
    used_from, used_to = [], set()
    for row in matches:
        name = row["match_id"]
        if name in seen:
            problems.append(f"{name}: listed twice")
        seen.add(name)
        pair = pairs.get(row["pair_id"])
        if pair is None:
            problems.append(f"{name}: unknown pair {row['pair_id']}")
            continue
        before, after = split_ids(row["from_commitments"]), split_ids(row["to_commitments"])
        if not before and not after:
            problems.append(f"{name}: both sides are empty")
        for ids, side in ((before, "from_document"), (after, "to_document")):
            for commitment_id in ids:
                if document_of.get(commitment_id) != pair[side]:
                    problems.append(f"{name}: {commitment_id} is not in {pair[side]}")
        other = pair["to_document"] if before else pair["from_document"]
        for sentence_id in split_ids(row["compare_with"]):
            if sentence_id not in texts.get(other, {}):
                problems.append(f"{name}: {sentence_id} is not in {other}")
        if row["confidence"] not in CONFIDENCE:
            problems.append(f"{name}: confidence must be sure or check")
        problems += check_review(row, document_of, pair)
        used_from += before
        used_to |= set(after)
    for commitment_id in document_of:
        if used_from.count(commitment_id) > 1:
            problems.append(f"{commitment_id}: earlier commitment is in more than one match")
        if commitment_id not in used_from and commitment_id not in used_to:
            problems.append(f"{commitment_id}: not in any match")
    return problems


def check_review(row, document_of, pair):
    """Return problems with the columns that a person fills in."""
    name, decision = row["match_id"], row["decision"].strip().lower()
    problems = []
    if decision not in DECISIONS:
        problems.append(f"{name}: decision must be agree, change or not a commitment")
    if decision and not row["checked_by"].strip():
        problems.append(f"{name}: has a decision but no name in checked_by")
    if row["checked_by"].strip() and not decision:
        problems.append(f"{name}: has a name in checked_by but no decision")
    corrected = row["corrected_to"].strip()
    if (decision == "change") != bool(corrected):
        problems.append(f"{name}: use corrected_to with the decision change, and only then")
    sides = (pair["from_document"], pair["to_document"])
    for commitment_id in split_ids(corrected):
        if commitment_id != "none" and document_of.get(commitment_id) not in sides:
            problems.append(f"{name}: corrected_to names unknown {commitment_id}")
    return problems


def check_ai_review(reviews, matches):
    """Return problems with the record of the AI's second reading."""
    problems, seen = [], set()
    current = {row["match_id"]: row for row in matches}
    for row in reviews:
        name, result = row["match_id"], row["result"]
        if name in seen:
            problems.append(f"{name}: reviewed twice in ai_review.csv")
        seen.add(name)
        if result not in AI_RESULTS:
            problems.append(f"{name}: unknown result {result} in ai_review.csv")
        if (result == "merged") == (name in current):
            problems.append(f"{name}: ai_review.csv and matches.csv disagree on whether it exists")
        elif name in current and row["to_after"] != current[name]["to_commitments"]:
            problems.append(f"{name}: to_after differs from matches.csv")
        if (result in ("changed", "merged")) != (row["to_before"] != row["to_after"]) \
                and result != "added":
            problems.append(f"{name}: result {result} does not fit the partners before and after")
        if not (row["reason"] and row["reviewed_by"] and row["reviewed_on"]):
            problems.append(f"{name}: reason, reviewer or date is missing in ai_review.csv")
    problems += [f"{name}: missing from ai_review.csv" for name in current if name not in seen]
    return problems


def count_reviewed(matches):
    """Return {pair_id: (reviewed, total, marked check)}."""
    counts = {}
    for row in matches:
        done, total, check = counts.get(row["pair_id"], (0, 0, 0))
        counts[row["pair_id"]] = (
            done + bool(row["decision"].strip()), total + 1,
            check + (row["confidence"] == "check"),
        )
    return counts


def load_all():
    """Return commitments, matches, pairs and the extracted texts."""
    commitments = read_csv(DATA / "commitments.csv", COMMITMENT_COLUMNS)
    matches = read_csv(DATA / "matches.csv", MATCH_COLUMNS)
    texts = {name: load_text(name) for name in {row["document_id"] for row in commitments}}
    return commitments, matches, load_lists()["pairs"], texts


def main():
    try:
        commitments, matches, pairs, texts = load_all()
        reviews = read_csv(DATA / "ai_review.csv", AI_REVIEW_COLUMNS)
    except FileNotFoundError as error:
        print(f"Missing file: {error.filename}")
        print("Run: python -m quiet_edits.fetch, then python -m quiet_edits.extract")
        return 1
    except ValueError as error:
        print("PROBLEM:", error)
        return 1
    problems = check_commitments(commitments, texts)
    problems += check_matches(matches, commitments, pairs, texts)
    problems += check_ai_review(reviews, matches)
    for problem in problems:
        print("PROBLEM:", problem)
    print(f"{len(commitments)} commitments, {len(matches)} matches, {len(problems)} problems")
    for pair_id, (done, total, check) in count_reviewed(matches).items():
        print(f"{pair_id}: {total} matches, {check} uncertain after the AI's second reading, "
              f"{done} reviewed by a person")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
