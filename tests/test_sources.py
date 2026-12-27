"""Tests for the source lists. They need no internet and no downloads."""

import copy

import pytest

from quiet_edits.sources import (
    COLUMNS, DATA, files_to_check, find_problems, load_lists, read_csv, sha256_of,
)


@pytest.fixture
def lists():
    return copy.deepcopy(load_lists())


def row_with(rows, **values):
    return next(r for r in rows if all(r[k] == v for k, v in values.items()))


def test_real_lists_have_no_problems(lists):
    assert find_problems(lists) == []


def test_the_original_six_documents_are_the_core_set(lists):
    core = {(p["from_document"], p["to_document"])
            for p in lists["pairs"] if p["set"] == "core"}
    assert core == {
        ("openai-pf-beta", "openai-pf-v2"),
        ("gdm-fsf-v2.0", "gdm-fsf-v3.0"),
        ("anthropic-rsp-v2.2", "anthropic-rsp-v3.0"),
    }


def test_each_file_name_is_used_by_one_document_or_page(lists):
    names = [row["file_name"] for row in lists["manifest"]]
    assert len(names) == len(set(names))
    assert set(names) <= set(files_to_check(lists))


def test_sha256_matches_a_known_value(tmp_path):
    file = tmp_path / "abc.txt"
    file.write_bytes(b"abc")
    assert sha256_of(file) == (
        "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )


# Each case breaks one value in one list. The checker must notice every time.
@pytest.mark.parametrize(
    "name, column, bad_value, message",
    [
        ("manifest", "sha256", "123", "sha256"),
        ("manifest", "publication_date", "Feb 2026", "publication_date"),
        ("manifest", "publication_date", "2025-02-30", "publication_date"),
        ("manifest", "retrieval_date", "", "retrieval_date"),
        ("manifest", "source_url", "", "source_url"),
        ("manifest", "archive_url", "https://example.com/a", "archive_url"),
        ("manifest", "announcement_url", "", "announcement_url"),
        ("manifest", "announcement_url", "https://example.com/a", "announcement differs"),
        ("manifest", "file_name", "../escape.pdf", "file_name"),
        ("manifest", "use", "variant", "must be marked coded"),
        ("manifest", "company", "Nobody", "not in companies.csv"),
        ("accounts", "document_id", "nothing", "not in the manifest"),
        ("accounts", "account_type", "tweet", "unknown account_type"),
        ("accounts", "status", "maybe", "status must be"),
        ("pairs", "to_document", "nothing", "not in the manifest"),
        ("pairs", "company", "Meta", "another company"),
        ("pairs", "set", "other", "core or extended"),
        ("companies", "status", "unsure", "unknown status"),
        ("companies", "status", "not_found", "disagree"),
        ("companies", "checked_on", "", "checked_on"),
        ("companies", "notes", "", "notes"),
    ],
)
def test_bad_values_are_reported(lists, name, column, bad_value, message):
    lists[name][0][column] = bad_value
    assert any(message in problem for problem in find_problems(lists))


@pytest.mark.parametrize("name", ["manifest", "accounts", "pairs", "companies"])
def test_repeated_rows_are_reported(lists, name):
    lists[name].append(dict(lists[name][0]))
    assert any("more than once" in problem for problem in find_problems(lists))


def test_swapped_versions_are_reported(lists):
    pair = lists["pairs"][0]
    pair["from_document"], pair["to_document"] = pair["to_document"], pair["from_document"]
    assert any("must come first" in problem for problem in find_problems(lists))


def test_coded_file_without_a_pair_is_reported(lists):
    lists["pairs"].pop()
    assert any("not in any pair" in problem for problem in find_problems(lists))


def test_missing_announcement_row_is_reported(lists):
    row = row_with(lists["accounts"], account_type="announcement_post")
    lists["accounts"].remove(row)
    assert any("no announcement_post" in problem for problem in find_problems(lists))


@pytest.mark.parametrize("status", ["not_found", "unverified"])
def test_missing_accounts_need_an_explanation(lists, status):
    row_with(lists["accounts"], status=status)["notes"] = ""
    assert any("where you looked" in problem for problem in find_problems(lists))


def test_two_hashes_for_one_file_are_reported(lists):
    row_with(lists["accounts"], account_type="in_document_changelog")["sha256"] = "0" * 64
    assert any("two different hashes" in problem for problem in find_problems(lists))


def test_files_saved_by_excel_can_be_read(tmp_path):
    text = (DATA / "pairs.csv").read_text(encoding="utf-8")
    copy_from_excel = tmp_path / "pairs.csv"
    copy_from_excel.write_text(text, encoding="utf-8-sig", newline="\r\n")
    columns = COLUMNS["pairs"]
    assert read_csv(copy_from_excel, columns) == read_csv(DATA / "pairs.csv", columns)


def test_missing_column_is_explained(tmp_path):
    file = tmp_path / "pairs.csv"
    file.write_text("pair_id,company\n1,Meta\n", encoding="utf-8")
    with pytest.raises(ValueError, match="missing columns: from_document"):
        read_csv(file, COLUMNS["pairs"])


@pytest.mark.parametrize("line", ["1", "1,2,3"])
def test_wrong_number_of_columns_is_explained(tmp_path, line):
    file = tmp_path / "small.csv"
    file.write_text(f"a,b\n{line}\n", encoding="utf-8")
    with pytest.raises(ValueError, match="line 2 has the wrong number"):
        read_csv(file, ["a", "b"])
