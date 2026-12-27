"""Tests for turning PDF lines into numbered sentences. No PDF is needed."""

import pytest

from quiet_edits import extract


def line(text, top=0, size=10, bold=False):
    return {"text": text, "size": size, "bold": bold, "top": top, "bottom": top + size}


def char(text, x0=0, size=10, top=100):
    return {"text": text, "x0": x0, "size": size, "top": top, "bottom": top + size}


@pytest.mark.parametrize("text, expected", [
    ("We test. We report.", ["We test.", "We report."]),
    ("We use tools, e.g. RAND levels. Then stop.", ["We use tools, e.g. RAND levels.", "Then stop."]),
    ("1. Test models. Then act.", ["1. Test models.", "Then act."]),
    ("We test.³ We report.", ["We test.³", "We report."]),
    ("We test. ¹⁷ The policy ends.", ["We test. ¹⁷", "The policy ends."]),
    ("It may be “safe.” We check.", ["It may be “safe.”", "We check."]),
    ("", []),
])
def test_split_sentences(text, expected):
    assert extract.split_sentences(text) == expected


def test_tidy_joins_footnote_digits_and_spaces():
    assert extract.tidy("a  b\u200b ¹ ⁷") == "a b ¹⁷"


def test_footnote_number_does_not_join_the_number_before_it():
    chars = [char("4"), char("1", size=6, top=99), char("6", size=6, top=99), char("5")]
    extract.mark_small_digits(chars)
    assert "".join(c["text"] for c in chars) == "4¹⁶5"


@pytest.mark.parametrize("top", [20, 300])
def test_small_digit_on_another_line_is_kept(top):
    chars = [char("4"), char("1", size=6, top=top)]
    extract.mark_small_digits(chars)
    assert chars[1]["text"] == "1"


def test_fix_corrects_one_line_ending():
    pages = [{"lines": [line("as they emerg"), line("other")], "tables": []}]
    fix = {"document_id": "d", "page": "1", "extracted": "emerg", "correct": "emerge"}
    extract.apply_fixes(pages, [fix])
    assert pages[0]["lines"][0]["text"] == "as they emerge"


@pytest.mark.parametrize("texts", [["nothing here"], ["they emerg", "we emerg"]])
def test_fix_stops_when_it_does_not_fit_exactly_once(texts):
    pages = [{"lines": [line(text) for text in texts], "tables": []}]
    fix = {"document_id": "d", "page": "1", "extracted": "emerg", "correct": "emerge"}
    with pytest.raises(ValueError, match="page 1"):
        extract.apply_fixes(pages, [fix])


def test_every_listed_fix_only_adds_to_the_end():
    rows = extract.read_csv(extract.DATA / "text_fixes.csv", extract.FIX_COLUMNS)
    assert rows
    for row in rows:
        assert row["correct"].startswith(row["extracted"])
        assert len(row["correct"]) == len(row["extracted"]) + 1


def test_sentences_get_page_section_and_kind():
    pages = [
        {"lines": [line("Testing", 0, size=16), line("We will test", 30), line("models. We may stop.", 42)],
         "tables": [{"top": 80, "rows": [["Level 1", ""], ["Level 2", "Act."]]}]},
        {"lines": [line("Next page text.", 0)], "tables": []},
    ]
    rows = extract.number_sentences(pages)
    assert [(r["sentence_id"], r["kind"], r["section"], r["text"]) for r in rows] == [
        ("p01-s01", "heading", "Testing", "Testing"),
        ("p01-s02", "text", "Testing", "We will test models."),
        ("p01-s03", "text", "Testing", "We may stop."),
        ("p01-s04", "table", "Testing", "Level 1"),
        ("p01-s05", "table", "Testing", "Level 2"),
        ("p01-s06", "table", "Testing", "Act."),
        ("p02-s01", "text", "Testing", "Next page text."),
    ]


def test_page_headers_and_numbers_are_left_out():
    pages = [{"lines": [line("Policy, page %d" % n, 0), line("Text number %s." % w, 50)], "tables": []}
             for n, w in enumerate(["one", "two", "three", "four"], start=1)]
    texts = [row["text"] for row in extract.number_sentences(pages)]
    assert texts == ["Text number one.", "Text number two.", "Text number three.", "Text number four."]


def test_bullets_stay_separate():
    pages = [{"lines": [line("We will:", 0), line("● test models", 12), line("● report", 24)], "tables": []}]
    assert [r["text"] for r in extract.number_sentences(pages)] == ["We will:", "● test models", "● report"]


def test_column_edges_that_cut_words_are_dropped():
    class Table:
        bbox = (0, 0, 100, 50)
        cells = [(0, 0, 30, 50), (30, 0, 60, 50), (60, 0, 100, 50)]
    words = [{"x0": 20, "x1": 40, "top": 10, "bottom": 20}, {"x0": 65, "x1": 90, "top": 10, "bottom": 20}]
    assert extract.edges_between_words(Table, words) == [0, 60, 100]
