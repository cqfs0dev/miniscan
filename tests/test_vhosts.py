from types import SimpleNamespace

import pytest

from miniscan.web import vhosts


def response(body: bytes, status=200):
    result = SimpleNamespace(
        status_code=status,
        headers={},
        closed=False,
    )
    result.iter_content = lambda chunk_size: iter((body,))
    result.close = lambda: setattr(result, "closed", True)
    return result


def test_discover_vhosts_reports_content_different_from_random_baseline(monkeypatch):
    calls = []

    def fake_get(url, headers, **kwargs):
        calls.append(headers["Host"])
        body = b"generic" if headers["Host"].startswith("zz-") else b"virtual site"
        return response(body)

    monkeypatch.setattr(vhosts.requests, "get", fake_get)

    hits = vhosts.discover_vhosts("http://web/", ["www", "api"], rate=1_000_000)

    assert hits == [
        {"hostname": "www.web", "status": 200, "size": 12},
        {"hostname": "api.web", "status": 200, "size": 12},
    ]
    assert calls[0].startswith("zz-")


def test_vhost_discovery_filters_identical_wildcard_response(monkeypatch):
    monkeypatch.setattr(vhosts.requests, "get", lambda *args, **kwargs: response(b"default"))

    assert vhosts.discover_vhosts("http://web/", ["www"], rate=1_000_000) == []


def test_vhost_discovery_rejects_public_targets_before_requests(monkeypatch):
    monkeypatch.setattr(
        vhosts.requests,
        "get",
        lambda *args, **kwargs: pytest.fail("no request should be sent"),
    )

    with pytest.raises(ValueError, match="limitées aux cibles du labo"):
        vhosts.discover_vhosts("https://example.com/", ["www"])


def test_vhost_discovery_rejects_invalid_label():
    with pytest.raises(ValueError, match="label de virtual host invalide"):
        vhosts.discover_vhosts("http://web/", ["../admin"])


def test_load_wordlist_skips_comments_blanks_and_duplicates(tmp_path):
    wordlist = tmp_path / "vhosts.txt"
    wordlist.write_text("# comment\nwww\napi\nwww\n\n", encoding="utf-8")

    assert vhosts.load_wordlist(str(wordlist)) == ["www", "api"]
