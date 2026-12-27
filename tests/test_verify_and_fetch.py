"""Tests for the hash checker and the downloader.

They use small fake files and a tiny web server on this computer.
"""

import gzip
import hashlib
import shutil
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

from quiet_edits import fetch, verify
from quiet_edits.sources import DATA

GOOD = b"original text"
ROW = {
    "file_name": "doc.pdf",
    "sha256": hashlib.sha256(GOOD).hexdigest(),
    "source_url": "https://example.com/doc.pdf",
    "archive_url": "https://web.archive.org/web/1id_/https://example.com/doc.pdf",
}


@pytest.fixture
def server(monkeypatch):
    """A web server that can misbehave. Yields its address and a visit counter."""
    visits = {}

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            visits[self.path] = visits.get(self.path, 0) + 1
            body = gzip.compress(GOOD) if self.path == "/gzip" else GOOD
            code = {"/gone": 404, "/busy": 503}.get(self.path, 200)
            if self.path == "/fails-once" and visits[self.path] == 1:
                code = 503
            self.send_response(code)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body[:4] if self.path == "/cut-off" else body)

        def log_message(self, *args):
            pass

    web = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=web.serve_forever, daemon=True).start()
    monkeypatch.setattr(fetch.time, "sleep", lambda seconds: None)
    yield f"http://127.0.0.1:{web.server_port}", visits
    web.shutdown()
    web.server_close()


@pytest.mark.parametrize("page", ["/ok", "/gzip", "/fails-once"])
def test_download_returns_the_original_bytes(server, page):
    assert fetch.download(server[0] + page) == GOOD


@pytest.mark.parametrize("page, visits", [("/gone", 1), ("/busy", 3), ("/cut-off", 3)])
def test_failed_downloads_are_reported_not_crashes(server, tmp_path, page, visits):
    row = dict(ROW, source_url=server[0] + page, archive_url=server[0] + "/gone")
    assert fetch.fetch_one(row, tmp_path).startswith("FAILED")
    assert list(tmp_path.iterdir()) == []
    if page != "/gone":
        assert server[1][page] == visits


def test_missing_pages_are_not_retried(server):
    with pytest.raises(OSError):
        fetch.download(server[0] + "/gone")
    assert server[1]["/gone"] == 1


def test_fetch_saves_a_matching_file(tmp_path):
    assert fetch.fetch_one(ROW, tmp_path, get=lambda url: GOOD) == "SAVED from company link"
    assert [p.name for p in tmp_path.iterdir()] == ["doc.pdf"]
    assert fetch.fetch_one(ROW, tmp_path, get=None) == "ALREADY HERE"


def test_fetch_uses_the_archive_when_the_company_file_changed(tmp_path):
    def get(url):
        return GOOD if "web.archive.org" in url else b"new text"

    assert fetch.fetch_one(ROW, tmp_path, get=get) == "SAVED from archive"


def test_fetch_saves_nothing_when_no_copy_matches(tmp_path):
    message = fetch.fetch_one(ROW, tmp_path, get=lambda url: b"new text")
    assert message.startswith("FAILED")
    assert list(tmp_path.iterdir()) == []


def test_fetch_never_overwrites_a_file(tmp_path):
    path = tmp_path / "doc.pdf"
    path.write_bytes(b"my own notes")
    assert fetch.fetch_one(ROW, tmp_path, get=lambda url: GOOD).startswith("FAILED")
    assert path.read_bytes() == b"my own notes"


def test_web_pages_come_only_from_the_archive(tmp_path):
    asked = []
    row = dict(ROW, file_name="post.html")
    fetch.fetch_one(row, tmp_path, get=lambda url: asked.append(url) or GOOD)
    assert asked == [ROW["archive_url"]]


def test_check_files_reports_ok_changed_and_missing(tmp_path):
    (tmp_path / "ok.pdf").write_bytes(GOOD)
    (tmp_path / "changed.pdf").write_bytes(GOOD + b".")
    files = {name: ROW for name in ("ok.pdf", "changed.pdf", "missing.pdf")}
    assert verify.check_files(files, tmp_path) == {
        "ok.pdf": "OK", "changed.pdf": "CHANGED", "missing.pdf": "MISSING",
    }


def test_verify_fails_when_files_are_missing(tmp_path, capsys):
    assert verify.main(raw=tmp_path) == 1
    assert "MISSING" in capsys.readouterr().out


def test_verify_explains_a_broken_list_instead_of_crashing(tmp_path, capsys):
    data = tmp_path / "data"
    shutil.copytree(DATA, data)
    (data / "pairs.csv").write_text("wrong,columns\n", encoding="utf-8")
    assert verify.main(data=data, raw=tmp_path) == 1
    assert "missing columns" in capsys.readouterr().out
