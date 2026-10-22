import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from miniscan.web import content


def make_response(status=404, body=b"missing", headers=None):
    response = SimpleNamespace(
        status_code=status,
        content=body,
        headers=headers or {},
        closed=False,
    )

    def close():
        response.closed = True

    response.iter_content = lambda chunk_size: iter((body,))
    response.close = close
    return response


def test_load_wordlist_ignores_comments_blanks_and_duplicates(tmp_path):
    wordlist = tmp_path / "words.txt"
    wordlist.write_text("# comment\n admin \n\nadmin\nbackup\n", encoding="utf-8")

    assert content.load_wordlist(str(wordlist)) == ["admin", "backup"]


@pytest.mark.parametrize("word", ["../etc", "a/../b", "/etc/passwd", "a?b", "a#b"])
def test_load_wordlist_rejects_unsafe_path_segments(tmp_path, word):
    wordlist = tmp_path / "words.txt"
    wordlist.write_text(f"{word}\n", encoding="utf-8")

    with pytest.raises(ValueError, match="entrée de wordlist invalide"):
        content.load_wordlist(str(wordlist))


def test_baseline_soft404_uses_random_path_and_returns_code_and_size(monkeypatch):
    calls = []
    response = make_response(status=404, body=b"not found")

    def fake_get(url, **kwargs):
        calls.append((url, kwargs))
        return response

    monkeypatch.setattr(content.requests, "get", fake_get)
    monkeypatch.setattr(content.random, "choices", lambda *args, **kwargs: list("abcdefghijkl"))

    assert content.baseline_soft404("http://web/") == (404, 9)
    assert calls[0][0] == "http://web/zz-abcdefghijkl"
    assert calls[0][1]["allow_redirects"] is False
    assert calls[0][1]["headers"] == content.UA
    assert response.closed is True


def test_discover_content_filters_soft404_and_keeps_location(monkeypatch):
    def fake_get(url, **kwargs):
        if "zz-" in url or url.endswith(("/missing", "/missing/")):
            return make_response(status=200, body=b"generic page")
        if url.endswith("/admin/"):
            return make_response(
                status=200,
                body=b"admin page",
                headers={"Content-Length": "10"},
            )
        if url.endswith("/backup/"):
            return make_response(status=301, body=b"", headers={"Location": "/backup/"})
        return make_response(status=404, body=b"not found")

    monkeypatch.setattr(content.requests, "get", fake_get)
    hits = content.discover_content(
        "http://web/",
        ["admin", "backup", "missing"],
        rate=1_000_000,
        max_workers=2,
    )

    assert {"path": "/admin/", "status": 200, "size": 10} in hits
    assert {"path": "/backup/", "status": 301, "size": 0, "location": "/backup/"} in hits
    assert all("missing" not in hit["path"] for hit in hits)


def test_discover_content_uses_shared_rate_limiter(monkeypatch):
    waits = []

    class FakeRateLimiter:
        def __init__(self, rate):
            assert rate == 12

        def wait(self):
            waits.append(True)

    monkeypatch.setattr(content, "RateLimiter", FakeRateLimiter)
    monkeypatch.setattr(
        content.requests,
        "get",
        lambda *args, **kwargs: make_response(status=404, body=b"missing"),
    )

    content.discover_content("http://web/", ["admin"], rate=12)

    assert len(waits) == 3


def test_soft404_that_returns_200_is_filtered(monkeypatch):
    monkeypatch.setattr(
        content.requests,
        "get",
        lambda *args, **kwargs: make_response(status=200, body=b"same not-found page"),
    )

    assert content.discover_content(
        "http://web/", ["admin", "backup"], rate=1_000_000
    ) == []


def test_extensions_are_included_in_candidates(monkeypatch):
    requested = []

    def fake_get(url, **kwargs):
        requested.append(url)
        if "zz-" in url:
            return make_response(status=404, body=b"missing")
        if url.endswith("/config.php"):
            return make_response(status=403, body=b"forbidden")
        return make_response(status=404, body=b"missing")

    monkeypatch.setattr(content.requests, "get", fake_get)

    hits = content.discover_content(
        "http://web",
        ["config"],
        extensions=("", ".php"),
        rate=1_000_000,
    )

    assert "http://web/config.php" in requested
    assert {"path": "/config.php", "status": 403, "size": 9} in hits


def test_recursion_fuzzes_discovered_directory_once(monkeypatch):
    requested = []

    def fake_get(url, **kwargs):
        requested.append(url)
        if "zz-" in url:
            return make_response(status=404, body=b"missing")
        if url.endswith("/admin/"):
            return make_response(status=200, body=b"directory")
        if url.endswith("/admin/login"):
            return make_response(status=403, body=b"forbidden")
        return make_response(status=404, body=b"missing")

    monkeypatch.setattr(content.requests, "get", fake_get)

    hits = content.discover_content(
        "http://web/",
        ["admin", "login"],
        recursive=True,
        rate=1_000_000,
        max_workers=2,
    )

    assert "http://web/admin/login" in requested
    assert {"path": "/admin/login", "status": 403, "size": 9} in hits
    assert not any(url.endswith("/admin/admin/login") for url in requested)


def test_recursion_is_disabled_by_default(monkeypatch):
    requested = []

    def fake_get(url, **kwargs):
        requested.append(url)
        if "zz-" in url:
            return make_response(status=404, body=b"missing")
        if url.endswith("/admin/"):
            return make_response(status=200, body=b"admin")
        return make_response(status=404, body=b"missing")

    monkeypatch.setattr(content.requests, "get", fake_get)
    content.discover_content("http://web/", ["admin"], rate=1_000_000)

    assert not any("/admin/admin" in url for url in requested)


def test_discovery_rejects_public_hosts_before_sending_requests(monkeypatch):
    monkeypatch.setattr(
        content.requests,
        "get",
        lambda *args, **kwargs: pytest.fail("request must not be sent"),
    )

    with pytest.raises(ValueError, match="limité"):
        content.discover_content("https://example.com/", ["admin"])


@pytest.mark.parametrize("rate", [0, -1, float("inf")])
def test_discover_content_rejects_invalid_rate(rate):
    with pytest.raises(ValueError, match="débit"):
        content.discover_content("http://web/", ["admin"], rate=rate)


def test_discover_content_rejects_invalid_extensions():
    with pytest.raises(ValueError, match="extension invalide"):
        content.discover_content("http://web/", ["admin"], extensions=("../",))


def test_discover_content_enforces_request_volume_limit():
    with pytest.raises(ValueError, match="limite 5000"):
        content.discover_content(
            "http://web/",
            [f"word{index}" for index in range(120)],
            extensions=("", ".php", ".bak"),
            recursive=True,
        )


def test_requests_errors_are_reported(monkeypatch):
    def fail(*args, **kwargs):
        import requests

        raise requests.Timeout("lab timeout")

    monkeypatch.setattr(content.requests, "get", fail)
    with pytest.raises(RuntimeError, match="échec de la requête d'inventaire"):
        content.discover_content("http://web/", ["admin"], rate=1_000_000)


def test_load_wordlist_finds_project_fixture():
    path = Path(__file__).parents[1] / "wordlists" / "common-mini.txt"

    words = content.load_wordlist(str(path))

    assert "admin" in words
    assert "backup" in words
    assert "secret" in words


@pytest.mark.skipif(
    os.environ.get("MINISCAN_CONTENT_LIVE") != "1",
    reason="définir MINISCAN_CONTENT_LIVE=1 dans le conteneur du labo",
)
def test_content_discovery_finds_lab_directories_and_filters_random_path():
    path = Path(__file__).parents[1] / "wordlists" / "common-mini.txt"
    hits = content.discover_content(
        "http://web/",
        content.load_wordlist(str(path)),
        rate=20,
        max_workers=5,
    )
    hit_paths = {hit["path"] for hit in hits}

    assert "/admin/" in hit_paths
    assert "/backup/" in hit_paths
    assert not any("zz-" in hit for hit in hit_paths)
