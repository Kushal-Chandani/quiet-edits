"""Download the source files into raw/, keeping only exact matches.

Run:  python -m quiet_edits.fetch

A file is saved only when its hash matches the source lists. Existing files
are never overwritten. If a company has replaced a file, its own link no
longer matches, so the script tries the Internet Archive copy.
"""

import gzip
import hashlib
import http.client
import os
import sys
import time
import urllib.request
import zlib
from concurrent.futures import ThreadPoolExecutor

from quiet_edits.sources import (
    RAW, files_to_check, find_problems, load_lists, sha256_of,
)

TIMEOUT_SECONDS = 60
TRIES = 3
# Everything that can go wrong with a connection or a half-finished download.
DOWNLOAD_ERRORS = (OSError, http.client.HTTPException, EOFError, zlib.error)


def unpack(content):
    """The archive stores some files gzip-compressed. Return the original."""
    return gzip.decompress(content) if content[:2] == b"\x1f\x8b" else content


def download(url):
    """Return the bytes at a URL, trying again if the connection fails."""
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    for attempt in range(1, TRIES + 1):
        try:
            with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as reply:
                return unpack(reply.read())
        except DOWNLOAD_ERRORS as error:
            code = getattr(error, "code", None)
            page_is_gone = code is not None and code < 500 and code != 429
            if page_is_gone or attempt == TRIES:
                raise
            time.sleep(5 * attempt)


def links_for(row):
    """Web pages change constantly, so for those use only the archive copy."""
    if row["file_name"].endswith(".html"):
        return [row["archive_url"]]
    return [row["source_url"], row["archive_url"]]


def save(path, content):
    """Write to a temporary file first, so a crash cannot leave half a file."""
    temporary = path.with_name(path.name + ".part")
    temporary.write_bytes(content)
    os.replace(temporary, path)


def fetch_one(row, folder, get=download):
    """Fetch one file and return a short message saying what happened."""
    path = folder / row["file_name"]
    if path.exists():
        if sha256_of(path) == row["sha256"]:
            return "ALREADY HERE"
        return "FAILED: a different file is already here; move it and try again"

    reasons = []
    for url in links_for(row):
        place = "archive" if url.startswith("https://web.archive.org/") else "company link"
        try:
            content = get(url)
        except DOWNLOAD_ERRORS as error:
            reasons.append(f"{place}: {error}")
            continue
        if hashlib.sha256(content).hexdigest() == row["sha256"]:
            save(path, content)
            return f"SAVED from {place}"
        reasons.append(f"{place}: the file there is different")
    return "FAILED: " + "; ".join(reasons)


def main():
    lists = load_lists()
    if find_problems(lists):
        print("The source lists have problems. Run: python -m quiet_edits.verify")
        return 1
    RAW.mkdir(exist_ok=True)
    rows = list(files_to_check(lists).values())
    failed = False
    # Four downloads at a time is quick without straining the archive.
    with ThreadPoolExecutor(max_workers=4) as pool:
        messages = pool.map(lambda row: fetch_one(row, RAW), rows)
        for row, message in zip(rows, messages):
            print(f"{row['file_name']}: {message}", flush=True)
            failed = failed or message.startswith("FAILED")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
