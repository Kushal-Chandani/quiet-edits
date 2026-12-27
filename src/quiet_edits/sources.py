"""Read the source lists in data/ and check that they are filled in correctly.

companies.csv  one row per company: what we found, or did not find
pairs.csv      one row per comparison: an earlier version and the next one
manifest.csv   one row per framework file
accounts.csv   one row per place where a company described a version
"""

import csv
import hashlib
import re
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data"
RAW = ROOT / "raw"

COLUMNS = {
    "companies": ["company", "country", "status", "evidence_url", "checked_on", "notes"],
    "pairs": ["pair_id", "company", "from_document", "to_document", "set", "notes"],
    "manifest": [
        "id", "company", "document", "version", "use", "publication_date",
        "date_source", "source_url", "archive_url", "retrieval_date", "sha256",
        "file_name", "announcement_url", "notes",
    ],
    "accounts": [
        "id", "document_id", "account_type", "status", "source_url", "archive_url",
        "retrieval_date", "sha256", "file_name", "location", "notes",
    ],
}
COMPANY_STATUSES = {
    "compared", "one_version", "guideline_for_others", "other_document",
    "not_public", "not_found",
}
ACCOUNT_TYPES = {"announcement_post", "in_document_changelog", "version_page"}
NO_LINK = {"NOT_FOUND", "UNVERIFIED"}


def read_csv(path, columns):
    """Return the rows of a CSV file as dictionaries.

    "utf-8-sig" also accepts files saved by Excel, which adds a hidden mark
    at the start.
    """
    with open(path, newline="", encoding="utf-8-sig") as file:
        reader = csv.DictReader(file)
        missing = [name for name in columns if name not in (reader.fieldnames or [])]
        if missing:
            raise ValueError(f"{path}: missing columns: {', '.join(missing)}")
        rows = list(reader)
    for number, row in enumerate(rows, start=2):
        if None in row or None in row.values():
            raise ValueError(f"{path}: line {number} has the wrong number of columns")
    return rows


def load_lists(folder=DATA):
    """Return all four lists as {"companies": rows, "pairs": rows, ...}."""
    return {name: read_csv(Path(folder) / f"{name}.csv", columns)
            for name, columns in COLUMNS.items()}


def sha256_of(path):
    """Return the SHA-256 hash of a file: a fingerprint of its exact bytes."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def files_to_check(lists):
    """Return {file name: row}, listing each file once.

    A changelog inside a framework PDF shares that PDF's file, so it adds
    nothing new to download.
    """
    files = {}
    for row in lists["manifest"] + lists["accounts"]:
        if row["file_name"]:
            files.setdefault(row["file_name"], row)
    return files


def _is_date(text):
    try:
        return date.fromisoformat(text).isoformat() == text
    except ValueError:
        return False


def _is_date_or_month(text):
    """Some documents print only a month, so 2026-02 is allowed."""
    return _is_date(text) or (len(text) == 7 and _is_date(text + "-01"))


def _repeated(values):
    return sorted({value for value in values if values.count(value) > 1})


def _check_file_fields(row, problems):
    """Check the columns that describe a downloaded file."""
    name = row["id"]
    if not re.fullmatch(r"[0-9a-f]{64}", row["sha256"]):
        problems.append(f"{name}: sha256 must be 64 lowercase hex characters")
    if not _is_date(row["retrieval_date"]):
        problems.append(f"{name}: retrieval_date must look like 2026-01-31")
    if not row["source_url"].startswith("https://"):
        problems.append(f"{name}: source_url is missing")
    if not row["archive_url"].startswith("https://web.archive.org/web/"):
        problems.append(f"{name}: archive_url is missing")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*\.(pdf|html)", row["file_name"]):
        problems.append(f"{name}: file_name must be a plain .pdf or .html name")


def _check_manifest(manifest, problems):
    for name in _repeated([row["id"] for row in manifest]):
        problems.append(f"manifest: id {name} is used more than once")
    for row in manifest:
        _check_file_fields(row, problems)
        if not _is_date_or_month(row["publication_date"]):
            problems.append(
                f"{row['id']}: publication_date must look like 2026-01-31 or 2026-01")
        if row["use"] not in {"coded", "variant", "baseline"}:
            problems.append(f"{row['id']}: use must be coded, variant or baseline")
        url = row["announcement_url"]
        if url not in NO_LINK and not url.startswith("https://"):
            problems.append(
                f"{row['id']}: announcement_url must be a link, NOT_FOUND or UNVERIFIED")


def _check_accounts(manifest, accounts, problems):
    for name in _repeated([row["id"] for row in accounts]):
        problems.append(f"accounts: id {name} is used more than once")
    document_ids = {row["id"] for row in manifest}
    for row in accounts:
        if row["document_id"] not in document_ids:
            problems.append(f"{row['id']}: document_id is not in the manifest")
        if row["account_type"] not in ACCOUNT_TYPES:
            problems.append(f"{row['id']}: unknown account_type")
        if row["status"] == "found":
            _check_file_fields(row, problems)
        elif row["status"] in {"not_found", "unverified"}:
            if not row["notes"]:
                problems.append(f"{row['id']}: say in notes where you looked")
        else:
            problems.append(f"{row['id']}: status must be found, not_found or unverified")

    # The two lists must agree about each announcement.
    posts = {row["document_id"]: row for row in accounts
             if row["account_type"] == "announcement_post"}
    for row in manifest:
        if row["use"] != "coded":
            continue
        post = posts.get(row["id"])
        if post is None:
            problems.append(f"{row['id']}: no announcement_post row in accounts")
            continue
        expected = post["source_url"] if post["status"] == "found" else post["status"].upper()
        if row["announcement_url"] != expected:
            problems.append(f"{row['id']}: announcement differs between the two lists")


def _check_pairs(manifest, pairs, problems):
    for name in _repeated([row["pair_id"] for row in pairs]):
        problems.append(f"pairs: pair_id {name} is used more than once")
    documents = {row["id"]: row for row in manifest}
    used = set()
    for row in pairs:
        if row["set"] not in {"core", "extended"}:
            problems.append(f"{row['pair_id']}: set must be core or extended")
        ends = [documents.get(row["from_document"]), documents.get(row["to_document"])]
        if None in ends:
            problems.append(f"{row['pair_id']}: a document is not in the manifest")
            continue
        used.update(end["id"] for end in ends)
        if any(end["use"] != "coded" for end in ends):
            problems.append(f"{row['pair_id']}: both documents must be marked coded")
        if any(end["company"] != row["company"] for end in ends):
            problems.append(f"{row['pair_id']}: documents belong to another company")
        if ends[0]["publication_date"] >= ends[1]["publication_date"]:
            problems.append(f"{row['pair_id']}: the earlier document must come first")
    for row in manifest:
        if row["use"] == "coded" and row["id"] not in used:
            problems.append(f"{row['id']}: marked coded but not in any pair")


def _check_companies(lists, problems):
    companies = lists["companies"]
    for name in _repeated([row["company"] for row in companies]):
        problems.append(f"companies: {name} is listed more than once")
    paired = {row["company"] for row in lists["pairs"]}
    known = {row["company"] for row in companies}
    for row in companies:
        name = row["company"]
        if row["status"] not in COMPANY_STATUSES:
            problems.append(f"{name}: unknown status")
        if (row["status"] == "compared") != (name in paired):
            problems.append(f"{name}: status and pairs.csv disagree")
        if not _is_date(row["checked_on"]):
            problems.append(f"{name}: checked_on must look like 2026-01-31")
        if not row["evidence_url"].startswith("https://") or not row["notes"]:
            problems.append(f"{name}: needs an evidence_url and notes")
    for name in sorted({row["company"] for row in lists["manifest"]} - known):
        problems.append(f"{name}: in the manifest but not in companies.csv")


def find_problems(lists):
    """Return a list of plain-language problems. An empty list means all good."""
    problems = []
    _check_manifest(lists["manifest"], problems)
    _check_accounts(lists["manifest"], lists["accounts"], problems)
    _check_pairs(lists["manifest"], lists["pairs"], problems)
    _check_companies(lists, problems)

    # One file must not be listed with two different hashes.
    hashes = {}
    for row in lists["manifest"] + lists["accounts"]:
        name = row["file_name"]
        if name and hashes.setdefault(name, row["sha256"]) != row["sha256"]:
            problems.append(f"{name}: listed with two different hashes")
    return problems
