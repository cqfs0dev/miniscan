import os

import pytest

from miniscan.scan import scanner
from miniscan.services import detect
from net.tcp import PortState


class FakeSocket:
    def __init__(self, replies):
        self.replies = iter(replies)
        self.sent = []
        self.timeout = None

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def settimeout(self, timeout):
        self.timeout = timeout

    def recv(self, size):
        reply = next(self.replies)
        if isinstance(reply, Exception):
            raise reply
        return reply

    def sendall(self, payload):
        self.sent.append(payload)


def test_grab_banner_returns_unsolicited_data_without_sending_probe(monkeypatch):
    fake_socket = FakeSocket([b"SSH-2.0-OpenSSH_9.6\r\n"])
    monkeypatch.setattr(detect.socket, "create_connection", lambda *args, **kwargs: fake_socket)

    banner = detect.grab_banner("web", 22, probe=b"unused", timeout=0.5)

    assert banner == b"SSH-2.0-OpenSSH_9.6\r\n"
    assert fake_socket.sent == []
    assert fake_socket.timeout == 0.5


def test_grab_banner_sends_read_only_probe_after_banner_timeout(monkeypatch):
    fake_socket = FakeSocket([TimeoutError(), b"redis_version:7.2.4\r\n"])
    monkeypatch.setattr(detect.socket, "create_connection", lambda *args, **kwargs: fake_socket)

    banner = detect.grab_banner("cache", 6379, probe=b"INFO server\r\n")

    assert banner == b"redis_version:7.2.4\r\n"
    assert fake_socket.sent == [b"INFO server\r\n"]


@pytest.mark.parametrize(
    ("banner", "service", "version"),
    [
        (b"SSH-2.0-OpenSSH_9.6\r\n", "ssh", "OpenSSH_9.6"),
        (b"# Server\r\nredis_version:7.2.4\r\n", "redis", "7.2.4"),
        (b"220 mail.example.test ESMTP\r\n", "ftp/smtp", None),
    ],
)
def test_identify_matches_known_spontaneous_signatures(monkeypatch, banner, service, version):
    monkeypatch.setattr(detect, "grab_banner", lambda *args, **kwargs: banner)

    result = detect.identify("service.test", 2222)

    assert result["service"] == service
    assert result["version"] == version
    assert result["banner"] == banner.decode().strip()
    assert result["source"] == "signature"


def test_identify_redis_sends_info_probe_and_extracts_version(monkeypatch):
    captured = {}

    def fake_grab_banner(host, port, probe=b"", timeout=2.0):
        captured.update(host=host, port=port, probe=probe, timeout=timeout)
        return b"# Server\r\nredis_version:7.2.4\r\n"

    monkeypatch.setattr(detect, "grab_banner", fake_grab_banner)

    result = detect.identify("cache", 6379, timeout=0.4)

    assert captured == {
        "host": "cache",
        "port": 6379,
        "probe": b"INFO server\r\n",
        "timeout": 0.4,
    }
    assert result["service"] == "redis"
    assert result["version"] == "7.2.4"


@pytest.mark.parametrize(
    ("port", "expected_url"),
    [
        (80, "http://web:80/"),
        (443, "https://web:443/"),
    ],
)
def test_identify_http_uses_server_and_powered_by_headers(monkeypatch, port, expected_url):
    captured = {}

    def fake_probe_http(url, method, timeout):
        captured.update(url=url, method=method, timeout=timeout)
        return {
            "status": 200,
            "headers": {
                "Server": "nginx/1.27.5",
                "X-Powered-By": "Labo-CMS/1.3",
                "Set-Cookie": "SESSION_ID=abc",
            },
            "final_url": url,
        }

    monkeypatch.setattr(detect, "probe_http", fake_probe_http)

    result = detect.identify("web", port, timeout=0.75)

    assert captured == {
        "url": expected_url,
        "method": "HEAD",
        "timeout": 0.75,
    }
    assert result == {
        "service": "nginx",
        "version": "1.27.5",
        "banner": ("Server: nginx/1.27.5; X-Powered-By: Labo-CMS/1.3; Set-Cookie: SESSION_ID=abc"),
        "source": "http-header",
    }


def test_identify_http_reports_probe_failure(monkeypatch):
    monkeypatch.setattr(
        detect,
        "probe_http",
        lambda *args, **kwargs: {
            "status": None,
            "headers": {},
            "final_url": "http://web:80/",
            "error": "timeout",
        },
    )

    with pytest.raises(RuntimeError, match="timeout"):
        detect.identify("web", 80)


def test_identify_http_recognizes_apache_server_header(monkeypatch):
    monkeypatch.setattr(
        detect,
        "probe_http",
        lambda url, method, timeout: {
            "status": 200,
            "headers": {"Server": "Apache/2.4.68 (Unix)"},
            "final_url": url,
        },
    )

    result = detect.identify("web2", 80)

    assert result["service"] == "apache"
    assert result["version"] == "2.4.68"
    assert result["source"] == "http-header"


def test_identify_returns_unknown_when_no_signature_matches(monkeypatch):
    monkeypatch.setattr(detect, "grab_banner", lambda *args, **kwargs: b"hello\r\n")

    result = detect.identify("service.test", 2222)

    assert result == {
        "service": "unknown",
        "version": None,
        "banner": "hello",
        "source": "none",
    }


def test_scan_result_only_identifies_open_ports(monkeypatch):
    calls = []

    def fake_identify(host, port, timeout):
        calls.append((host, port, timeout))
        return {
            "service": "nginx",
            "version": "1.27.5",
            "banner": "Server: nginx/1.27.5",
            "source": "http-header",
        }

    monkeypatch.setattr(scanner, "identify", fake_identify)
    result = scanner.ScanResult(
        host="web",
        ports={80: PortState.OPEN, 22: PortState.CLOSED, 443: PortState.FILTERED},
    )

    services = result.identify_services(timeout=0.5)

    assert calls == [("web", 80, 0.5)]
    assert services[80]["service"] == "nginx"
    assert result.services == services


def test_scan_host_can_opt_in_to_service_identification(monkeypatch):
    monkeypatch.setattr(scanner, "probe_tcp", lambda *args, **kwargs: PortState.OPEN)
    monkeypatch.setattr(
        scanner,
        "identify",
        lambda host, port, timeout: {
            "service": "http",
            "version": None,
            "banner": "HTTP 200",
            "source": "http-header",
        },
    )

    result = scanner.scan_host(
        "web", ports=(80, 22), randomize=False, retries=0, identify_open_ports=True
    )

    assert result.services[80]["service"] == "http"
    assert result.services[22]["service"] == "http"


@pytest.mark.skipif(
    os.environ.get("MINISCAN_SERVICES_LIVE") != "1",
    reason="définir MINISCAN_SERVICES_LIVE=1 dans le conteneur du labo",
)
def test_service_detection_on_lab_services():
    web = detect.identify("web", 80)
    web2 = detect.identify("web2", 80)
    redis = detect.identify("cache", 6379)

    assert web["service"] == "nginx"
    assert web2["service"] == "apache"
    assert redis["service"] == "redis"
    assert redis["version"]
