import base64
import os
from types import SimpleNamespace

import pytest

from miniscan.web import fingerprint as web_fingerprint


def test_favicon_hash_uses_shodan_mmh3_convention(monkeypatch):
    response = SimpleNamespace(status_code=200, content=b"icon bytes")
    monkeypatch.setattr(web_fingerprint.requests, "get", lambda *args, **kwargs: response)
    encoded = base64.encodebytes(response.content)
    expected_hash = web_fingerprint.mmh3.hash(encoded)

    result = web_fingerprint.favicon_hash("http://web/", timeout=0.4)

    assert result == expected_hash


def test_favicon_hash_matches_a_catalogued_test_fixture(monkeypatch):
    content = b"miniscan test fixture: wordpress favicon"
    response = SimpleNamespace(status_code=200, content=content)
    monkeypatch.setattr(web_fingerprint.requests, "get", lambda *args, **kwargs: response)

    result = web_fingerprint.favicon_hash("http://web/")

    assert result == -700965938
    assert web_fingerprint.FAVICON_SIGNATURES[result] == "WordPress (test fixture)"


def test_favicon_hash_ignores_missing_icon(monkeypatch):
    response = SimpleNamespace(status_code=404, content=b"")
    monkeypatch.setattr(web_fingerprint.requests, "get", lambda *args, **kwargs: response)

    assert web_fingerprint.favicon_hash("http://web") is None


@pytest.mark.parametrize("timeout", [0, -1, float("inf")])
def test_fingerprint_rejects_invalid_timeouts(timeout):
    with pytest.raises(ValueError, match="strictement positif"):
        web_fingerprint.fingerprint("http://web/", timeout=timeout)


def test_fingerprint_combines_headers_cookies_html_favicon_and_cdn(monkeypatch):
    response = SimpleNamespace(
        headers={
            "Server": "nginx/1.27.5",
            "X-Powered-By": "PHP/8.3",
            "Set-Cookie": "PHPSESSID=abc",
            "CF-RAY": "abc123",
        },
        text=(
            '<meta name="generator" content="Labo-CMS/1.3">'
            '<script src="/_next/static/app.js"></script>'
        ),
    )
    monkeypatch.setattr(web_fingerprint.requests, "get", lambda *args, **kwargs: response)
    monkeypatch.setattr(
        web_fingerprint,
        "favicon_hash",
        lambda url, timeout: next(iter(web_fingerprint.FAVICON_SIGNATURES)),
    )

    result = web_fingerprint.fingerprint("http://web/", timeout=0.7)

    assert result == {
        "technos": {
            "nginx",
            "PHP",
            "Labo-CMS/1.3",
            "Next.js",
            next(iter(web_fingerprint.FAVICON_SIGNATURES.values())),
        },
        "generator": "Labo-CMS/1.3",
        "favicon": next(iter(web_fingerprint.FAVICON_SIGNATURES)),
        "cdn": "Cloudflare",
    }


def test_fingerprint_matches_headers_case_insensitively(monkeypatch):
    response = SimpleNamespace(
        headers={"sErVeR": "Apache/2.4.68", "set-cookie": "JSESSIONID=abc"},
        text="",
    )
    monkeypatch.setattr(web_fingerprint.requests, "get", lambda *args, **kwargs: response)
    monkeypatch.setattr(web_fingerprint, "favicon_hash", lambda *args, **kwargs: None)

    result = web_fingerprint.fingerprint("http://web2/")

    assert result["technos"] == {"Apache httpd", "Java"}
    assert result["cdn"] is None


def test_scan_result_fingerprints_only_open_identified_web_services(monkeypatch):
    from miniscan.scan import scanner
    from net.tcp import PortState

    calls = []

    def fake_fingerprint(url, timeout):
        calls.append((url, timeout))
        return {"technos": {"Apache httpd"}, "generator": None, "favicon": None, "cdn": None}

    monkeypatch.setattr(scanner, "fingerprint", fake_fingerprint)
    result = scanner.ScanResult(
        host="web",
        ports={80: PortState.OPEN, 443: PortState.OPEN, 22: PortState.OPEN, 8080: PortState.CLOSED},
        services={
            80: {"service": "nginx", "version": None, "banner": "", "source": "signature"},
            443: {"service": "apache", "version": None, "banner": "", "source": "signature"},
            22: {"service": "ssh", "version": None, "banner": "", "source": "signature"},
            8080: {"service": "nginx", "version": None, "banner": "", "source": "signature"},
        },
    )

    findings = result.fingerprint_web_services(timeout=0.8)

    assert calls == [("http://web:80/", 0.8), ("https://web:443/", 0.8)]
    assert set(findings) == {80, 443}


def test_scan_host_can_opt_in_to_web_fingerprinting(monkeypatch):
    from miniscan.scan import scanner
    from net.tcp import PortState

    monkeypatch.setattr(scanner, "probe_tcp", lambda *args, **kwargs: PortState.OPEN)
    monkeypatch.setattr(
        scanner,
        "identify",
        lambda host, port, timeout: {
            "service": "nginx",
            "version": None,
            "banner": "Server: nginx",
            "source": "http-header",
        },
    )
    monkeypatch.setattr(
        scanner,
        "fingerprint",
        lambda url, timeout: {
            "technos": {"nginx"},
            "generator": None,
            "favicon": None,
            "cdn": None,
        },
    )

    result = scanner.scan_host("web", ports=(80,), randomize=False, retries=0, fingerprint_web=True)

    assert result.web_fingerprints[80]["technos"] == {"nginx"}


@pytest.mark.skipif(
    os.environ.get("MINISCAN_FINGERPRINT_LIVE") != "1",
    reason="définir MINISCAN_FINGERPRINT_LIVE=1 dans le conteneur du labo",
)
def test_fingerprints_lab_web_services():
    from miniscan.scan.scanner import scan_host

    web = web_fingerprint.fingerprint("http://web/")
    web2 = web_fingerprint.fingerprint("http://web2/")
    scanned_web = scan_host(
        "web",
        ports=(80,),
        randomize=False,
        retries=0,
        fingerprint_web=True,
    )

    assert "nginx" in web["technos"]
    assert web["cdn"] is None
    assert "Apache httpd" in web2["technos"]
    assert "nginx" in scanned_web.web_fingerprints[80]["technos"]
