import os
from types import SimpleNamespace

import pytest
import requests

from miniscan.http_custom import client, raw


def test_probe_http_returns_interesting_headers_without_following_redirects(monkeypatch):
    captured = {}
    response = SimpleNamespace(
        status_code=302,
        headers={
            "Server": "nginx",
            "X-Powered-By": "Labo-CMS/1.3",
            "Ignored": "value",
        },
    )

    def fake_request(method, url, **kwargs):
        captured.update(method=method, url=url, **kwargs)
        return response

    monkeypatch.setattr(client.requests, "request", fake_request)
    result = client.probe_http("http://web/", method="GET")

    assert result == {
        "status": 302,
        "headers": {"Server": "nginx", "X-Powered-By": "Labo-CMS/1.3"},
        "final_url": "http://web/",
    }
    assert captured["allow_redirects"] is False
    assert captured["headers"]["User-Agent"] == "miniscan/0.1 (labo pedagogique)"


def test_probe_http_reports_timeout(monkeypatch):
    def timeout(*args, **kwargs):
        raise requests.exceptions.Timeout()

    monkeypatch.setattr(client.requests, "request", timeout)

    assert client.probe_http("http://example.test/") == {
        "status": None,
        "headers": {},
        "final_url": "http://example.test/",
        "error": "timeout",
    }


def test_probe_http_reports_connection_error(monkeypatch):
    def connection_error(*args, **kwargs):
        raise requests.exceptions.ConnectionError("refused")

    monkeypatch.setattr(client.requests, "request", connection_error)

    result = client.probe_http("http://example.test/")
    assert result["status"] is None
    assert result["error"] == "connexion: refused"


def test_get_status_returns_probe_status(monkeypatch):
    monkeypatch.setattr(
        client,
        "probe_http",
        lambda url, method, timeout: {"status": 404, "headers": {}, "final_url": url},
    )

    assert client.get_status("http://web/inexistant") == 404


class FakeSocket:
    def __init__(self, chunks):
        self.chunks = iter(chunks)
        self.sent = b""
        self.timeout = None
        self.address = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def settimeout(self, timeout):
        self.timeout = timeout

    def connect(self, address):
        self.address = address

    def sendall(self, payload):
        self.sent = payload

    def recv(self, size):
        return next(self.chunks)


def test_http_head_raw_sends_head_and_reads_until_peer_closes(monkeypatch):
    sock = FakeSocket([b"HTTP/1.0 200 OK\r\nServer: nginx\r\n", b"\r\n", b""])
    monkeypatch.setattr(raw.socket, "socket", lambda *args: sock)

    result = raw.http_head_raw("web", path="/admin/", timeout=1.25)

    assert result == "HTTP/1.0 200 OK\r\nServer: nginx\r\n\r\n"
    assert sock.sent == b"HEAD /admin/ HTTP/1.0\r\nHost: web\r\n\r\n"
    assert sock.address == ("web", 80)
    assert sock.timeout == 1.25


def test_http_head_raw_rejects_invalid_request_path():
    with pytest.raises(ValueError):
        raw.http_head_raw("web", path="admin")


def test_get_certificate_sans_uses_sni_and_returns_dns_names(monkeypatch):
    class FakeRawSocket:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    class FakeTlsSocket:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def getpeercert(self):
            return {
                "subjectAltName": (
                    ("DNS", "example.com"),
                    ("IP Address", "192.0.2.1"),
                    ("DNS", "www.example.com"),
                )
            }

    class FakeContext:
        def wrap_socket(self, raw_socket, server_hostname):
            assert isinstance(raw_socket, FakeRawSocket)
            assert server_hostname == "example.com"
            return FakeTlsSocket()

    monkeypatch.setattr(client.ssl, "create_default_context", FakeContext)
    monkeypatch.setattr(
        client.socket, "create_connection", lambda address, timeout: FakeRawSocket()
    )

    assert client.get_certificate_sans("https://example.com/path", timeout=2) == [
        "example.com",
        "www.example.com",
    ]


def test_get_certificate_sans_requires_https():
    with pytest.raises(ValueError, match="URL HTTPS"):
        client.get_certificate_sans("http://example.com/")


@pytest.mark.skipif(
    not os.environ.get("MINISCAN_HTTP_URL"),
    reason="définir MINISCAN_HTTP_URL pour tester le labo HTTP actif",
)
def test_labo_http_home_returns_200_and_server_header():
    base_url = os.environ["MINISCAN_HTTP_URL"].rstrip("/")
    result = client.probe_http(f"{base_url}/")

    assert result["status"] == 200
    assert "Server" in result["headers"]
    assert client.get_status(f"{base_url}/admin/") == 200
    assert client.get_status(f"{base_url}/inexistant") == 404
