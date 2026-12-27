"""Tests for the match checks and the review page, on small made-up data."""

import csv

import pytest

from quiet_edits import matches, review
from quiet_edits.sources import DATA, load_lists, read_csv

PAIR = {"pair_id": "x", "from_document": "old", "to_document": "new"}


def sentence(number, text):
    return {"sentence_id": f"p01-s{number:02}", "page": "1", "section": "S", "kind": "text", "text": text}


@pytest.fixture
def texts():
    old = [sentence(1, "We will test models."), sentence(2, "We will stop.")]
    new = [sentence(1, "We may test <b>models</b>."), sentence(2, "We must report.")]
    return {name: {row["sentence_id"]: row for row in rows} for name, rows in (("old", old), ("new", new))}


def commitment(name, document, number, excerpt):
    return {"commitment_id": name, "document_id": document, "page": "1", "section": "S",
            "topic": "Topic " + name, "sentence_ids": f"p01-s{number:02}", "also_at": "",
            "excerpt": excerpt, "doubt": ""}


@pytest.fixture
def commitments():
    return [commitment("a1", "old", 1, "We will test models."), commitment("a2", "old", 2, "We will stop."),
            commitment("b1", "new", 1, "We may test")]


def match(name, before, after, **more):
    row = dict.fromkeys(matches.MATCH_COLUMNS, "")
    row.update(match_id=name, pair_id="x", from_commitments=before, to_commitments=after,
               confidence="check", reason="r")
    return {**row, **more}


@pytest.fixture
def rows():
    return [match("m1", "a1", "b1"), match("m2", "a2", "", compare_with="p01-s02")]


def problems(rows, commitments, texts):
    return matches.check_matches(rows, commitments, [PAIR], texts)


def test_good_data_has_no_problems(rows, commitments, texts):
    assert matches.check_commitments(commitments, texts) == []
    assert problems(rows, commitments, texts) == []


@pytest.mark.parametrize("change, expected", [
    ({"excerpt": "We will never test"}, "excerpt is not in the document"),
    ({"excerpt": ""}, "excerpt is not in the document"),
    ({"sentence_ids": "p09-s01"}, "unknown or missing sentences"),
    ({"also_at": "p09-s01"}, "unknown or missing sentences"),
    ({"sentence_ids": ""}, "unknown or missing sentences"),
    ({"page": "2"}, "page does not match"),
    ({"document_id": "other"}, "unknown document"),
    ({"commitment_id": "a2"}, "listed twice"),
])
def test_bad_commitments_are_reported(change, expected, commitments, texts):
    commitments[0].update(change)
    assert any(expected in p for p in matches.check_commitments(commitments, texts))


def test_long_excerpt_is_reported(commitments, texts):
    long = " ".join(["word"] * (matches.MAX_WORDS + 1))
    texts["old"]["p01-s01"]["text"] = commitments[0]["excerpt"] = long
    assert any("longer than" in p for p in matches.check_commitments(commitments, texts))


@pytest.mark.parametrize("change, expected", [
    ({"pair_id": "y"}, "unknown pair"),
    ({"to_commitments": "a2"}, "is not in new"),
    ({"from_commitments": "zz"}, "zz is not in old"),
    ({"from_commitments": "", "to_commitments": ""}, "both sides are empty"),
    ({"from_commitments": "a1;a2"}, "more than one match"),
    ({"from_commitments": ""}, "a1: not in any match"),
    ({"to_commitments": ""}, "b1: not in any match"),
    ({"compare_with": "p09-s09"}, "p09-s09 is not in new"),
    ({"confidence": "maybe"}, "confidence must be"),
    ({"match_id": "m2"}, "listed twice"),
    ({"decision": "yes", "checked_by": "K"}, "decision must be"),
    ({"decision": "agree"}, "no name in checked_by"),
    ({"checked_by": "K"}, "no decision"),
    ({"decision": "change", "checked_by": "K"}, "use corrected_to"),
    ({"decision": "agree", "checked_by": "K", "corrected_to": "none"}, "use corrected_to"),
    ({"decision": "change", "checked_by": "K", "corrected_to": "zz"}, "unknown zz"),
])
def test_bad_matches_are_reported(change, expected, rows, commitments, texts):
    rows[0].update(change)
    assert any(expected in p for p in problems(rows, commitments, texts))


@pytest.mark.parametrize("review_columns", [
    {"decision": "agree", "checked_by": "K"},
    {"decision": "Not a commitment", "checked_by": "K"},
    {"decision": "change", "checked_by": "K", "corrected_to": "none"},
    {"decision": "change", "checked_by": "K", "corrected_to": "b1;a2"},
])
def test_good_reviews_are_accepted(review_columns, rows, commitments, texts):
    rows[0].update(review_columns)
    assert problems(rows, commitments, texts) == []


def reading(name, result, before, after, **more):
    return {"match_id": name, "pair_id": "x", "result": result, "to_before": before, "to_after": after,
            "reason": "r", "reviewed_by": "ai", "reviewed_on": "2027-01-01", **more}


@pytest.fixture
def readings():
    return [reading("m1", "changed", "b2", "b1"), reading("m2", "kept", "", ""), reading("m3", "merged", "b1", "")]


def test_good_ai_review_has_no_problems(readings, rows):
    assert matches.check_ai_review(readings, rows) == []


@pytest.mark.parametrize("change, expected", [
    ({"result": "perfect"}, "unknown result"),
    ({"result": "kept"}, "does not fit"),
    ({"to_before": "b1"}, "does not fit"),
    ({"result": "merged"}, "disagree on whether it exists"),
    ({"match_id": "m9"}, "disagree on whether it exists"),
    ({"match_id": "m9"}, "m1: missing from"),
    ({"match_id": "m2"}, "reviewed twice"),
    ({"to_after": "b3"}, "to_after differs"),
    ({"reason": ""}, "is missing"),
    ({"reviewed_by": ""}, "is missing"),
])
def test_bad_ai_review_is_reported(change, expected, readings, rows):
    readings[0].update(change)
    assert any(expected in p for p in matches.check_ai_review(readings, rows))


def test_real_ai_review_fits_and_leaves_the_human_columns_alone():
    rows = read_csv(DATA / "matches.csv", matches.MATCH_COLUMNS)
    reviews = read_csv(DATA / "ai_review.csv", matches.AI_REVIEW_COLUMNS)
    assert matches.check_ai_review(reviews, rows) == []
    readers = {row["reviewed_by"] for row in reviews}
    assert not readers & {row["checked_by"] for row in rows}


def test_excerpt_starts_where_asked_and_is_cut():
    assert matches.make_excerpt("1. We will test.") == "We will test."
    assert matches.make_excerpt("Because of this, we will test.", "we will") == "we will test."
    assert matches.make_excerpt("word " * 60) == " ".join(["word"] * matches.MAX_WORDS) + " …"
    with pytest.raises(ValueError):
        matches.make_excerpt("We will test.", "not there")


def test_page_shows_both_sides_and_escapes_document_text(rows, commitments, texts):
    by_id = {row["commitment_id"]: row for row in commitments}
    page = review.build_page(PAIR, rows, by_id, texts)
    assert "We will test models." in page
    assert "We may test &lt;b&gt;models&lt;/b&gt;." in page
    assert "<b>models" not in page
    assert "No partner found" in page
    assert page.count("<article") == 2
    assert " checked>" not in page  # nothing is decided for the reviewer
    assert 'data-match="a1&gt;b1"' in page


def test_uncertain_matches_come_first(rows, commitments, texts):
    rows[0]["confidence"] = "sure"
    page = review.build_page(PAIR, rows, {row["commitment_id"]: row for row in commitments}, texts)
    assert page.index('id="m2"') < page.index('id="m1"')


def test_promises_not_on_the_list_are_found(commitments, texts):
    by_id = {row["commitment_id"]: row for row in commitments}
    assert review.unlisted_sentences(texts["new"], by_id, "new") == ["p01-s02"]
    assert review.unlisted_sentences(texts["old"], by_id, "old") == []


def decision(name, by="K", **more):
    return {"match_id": name, "decision": "agree", "corrected_to": "", "checked_by": by,
            "checked_on": "2027-01-02", "notes": "", **more}


def test_merge_changes_only_the_human_columns(rows):
    merged, found = review.merge(rows, [decision("m1", notes="ok")])
    assert found == []
    assert merged[1] == rows[1]
    for column in matches.MATCH_COLUMNS:
        if column not in matches.HUMAN_COLUMNS:
            assert merged[0][column] == rows[0][column]
    assert (merged[0]["decision"], merged[0]["notes"]) == ("agree", "ok")
    assert rows[0]["decision"] == ""


def test_merge_reports_unknown_repeated_and_other_reviewer(rows):
    rows[0].update(decision="agree", checked_by="Someone else")
    found = review.merge(rows, [decision("m1"), decision("m1"), decision("m9")])[1]
    assert any("no such match" in p for p in found)
    assert any("twice" in p for p in found)
    assert any("already reviewed by Someone else" in p for p in found)


def write(path, columns, rows):
    with open(path, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, columns)
        writer.writeheader()
        writer.writerows(rows)


@pytest.fixture
def saved(tmp_path, monkeypatch, rows, commitments, texts):
    path = tmp_path / "matches.csv"
    write(path, matches.MATCH_COLUMNS, rows)
    monkeypatch.setattr(review, "load_all", lambda: (
        commitments, read_csv(path, matches.MATCH_COLUMNS), [PAIR], texts))
    return path


def test_save_review_writes_good_decisions(saved, tmp_path):
    write(tmp_path / "r.csv", ["match_id", *matches.HUMAN_COLUMNS], [decision("m2", notes='a "quote", yes')])
    assert review.save_review(tmp_path / "r.csv", saved) == 0
    rows = read_csv(saved, matches.MATCH_COLUMNS)
    assert [row["decision"] for row in rows] == ["", "agree"]
    assert rows[1]["notes"] == 'a "quote", yes'


def test_save_review_changes_nothing_when_there_is_a_problem(saved, tmp_path):
    before = saved.read_bytes()
    write(tmp_path / "r.csv", ["match_id", *matches.HUMAN_COLUMNS], [decision("m1"), decision("m2", by="")])
    assert review.save_review(tmp_path / "r.csv", saved) == 1
    assert saved.read_bytes() == before


def test_missing_or_wrong_file_gives_a_message(capsys, tmp_path, saved):
    assert review.main([str(tmp_path / "absent.csv")]) == 1
    (tmp_path / "wrong.csv").write_text("a,b\n1,2\n")
    assert review.main([str(tmp_path / "wrong.csv")]) == 1
    output = capsys.readouterr().out
    assert "Missing file" in output and "missing columns" in output


def test_real_lists_fit_together_without_the_pdfs():
    commitments = read_csv(DATA / "commitments.csv", matches.COMMITMENT_COLUMNS)
    rows = read_csv(DATA / "matches.csv", matches.MATCH_COLUMNS)
    pairs = load_lists()["pairs"]
    for row in rows:
        row["compare_with"] = ""  # needs the extracted text, which is not in the repository
    assert matches.check_matches(rows, commitments, pairs, {}) == []
    assert all(len(c["excerpt"].split()) <= matches.MAX_WORDS + 1 for c in commitments)
