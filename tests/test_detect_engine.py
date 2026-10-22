from types import SimpleNamespace

import pytest

from miniscan.detect import engine


def response(body=b"ref: refs/heads/main", status=200):
    result = SimpleNamespace(status_code=status, headers={}, closed=False)
    result.iter_content = lambda chunk_size: iter((body,))
    result.close = lambda: setattr(result, "closed", True)
    return result


def test_scan_templates_detects_only_matching_get_template(monkeypatch):
    requests = []

    def fake_get(url, **kwargs):
        requests.append((url, kwargs))
        return response()

    monkeypatch.setattr(engine.requests, "get", fake_get)

    findings = engine.scan_templates("http://web/")

    assert findings == [
        {
            "template_id": "exposed-git",
            "name": "Repertoire .git expose",
            "severity": "info",
            "url": "http://web/.git/HEAD",
            "status": 200,
            "evidence": ["ref:"],
        }
    ]
    assert requests[0][1]["allow_redirects"] is False


def test_scan_templates_ignores_non_matching_response(monkeypatch):
    monkeypatch.setattr(engine.requests, "get", lambda *args, **kwargs: response(b"not found", 404))

    assert engine.scan_templates("http://web/") == []


def test_scan_templates_rejects_non_lab_url_before_request(monkeypatch):
    monkeypatch.setattr(
        engine.requests,
        "get",
        lambda *args, **kwargs: pytest.fail("no request should be sent"),
    )

    with pytest.raises(ValueError, match="limitées aux cibles du labo"):
        engine.scan_templates("https://example.com/")


def test_template_path_cannot_escape_base_url(tmp_path):
    template = tmp_path / "bad.yml"
    template.write_text(
        "id: bad\ninfo: {name: bad, severity: info}\n"
        "request: {method: GET, path: //evil.test/x}\n"
        "matchers: {status: [200]}\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="chemin de template invalide"):
        engine._load_template(template)
