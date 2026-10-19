import math
import re
import socket
from typing import TypedDict

from miniscan.http_custom.client import probe_http

READ_ONLY_PROBES = {
    "redis": b"INFO server\r\n",
}
HTTP_PORTS = frozenset((80, 443, 3000, 5000, 8000, 8080, 8443, 8888))
MAX_BANNER_BYTES = 4096

SIGNATURES = (
    (re.compile(rb"^SSH-\d+\.\d+-(?P<version>[^\r\n]+)"), "ssh"),
    (re.compile(rb"redis_version:(?P<version>[^\r\n]+)", re.IGNORECASE), "redis"),
    (re.compile(rb"^220[ -].*(?:FTP|SMTP)", re.IGNORECASE), "ftp/smtp"),
)
SERVER_VERSION = re.compile(r"(?P<service>[A-Za-z][A-Za-z0-9_.+-]*)/(?P<version>[^\s;]+)")


class ServiceInfo(TypedDict):
    service: str
    version: str | None
    banner: str
    source: str


def grab_banner(host: str, port: int, probe: bytes = b"", timeout: float = 2.0) -> bytes:
    """Read an unsolicited banner, then optionally send a read-only probe."""
    if not 1 <= port <= 65535:
        raise ValueError(f"port invalide : {port}")
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("le délai doit être strictement positif et fini")

    with socket.create_connection((host, port), timeout=timeout) as connection:
        connection.settimeout(timeout)
        try:
            banner = connection.recv(MAX_BANNER_BYTES)
        except TimeoutError:
            banner = b""
        if banner or not probe:
            return banner

        connection.sendall(probe)
        try:
            return connection.recv(MAX_BANNER_BYTES)
        except TimeoutError:
            return b""


def _service_from_http(host: str, port: int, timeout: float) -> ServiceInfo:
    scheme = "https" if port in (443, 8443) else "http"
    url_host = f"[{host}]" if ":" in host and not host.startswith("[") else host
    result = probe_http(f"{scheme}://{url_host}:{port}/", method="HEAD", timeout=timeout)
    if result["status"] is None:
        error = result.get("error", "aucune réponse HTTP")
        raise RuntimeError(f"échec de l'identification HTTP sur {host}:{port} : {error}")

    headers = result["headers"]
    server = headers.get("Server", "")
    powered_by = headers.get("X-Powered-By", "")
    cookie = headers.get("Set-Cookie", "")
    banner = "; ".join(
        f"{name}: {value}"
        for name, value in (
            ("Server", server),
            ("X-Powered-By", powered_by),
            ("Set-Cookie", cookie),
        )
        if value
    )
    identity = server or powered_by
    match = SERVER_VERSION.search(identity)
    if match:
        service = match.group("service").lower()
        version = match.group("version")
    elif identity:
        service = identity.split()[0].split("/")[0].lower()
        version = None
    else:
        service = "http"
        version = None

    return {
        "service": service,
        "version": version,
        "banner": banner or f"HTTP {result['status']}",
        "source": "http-header",
    }


def _match_signature(banner: bytes) -> ServiceInfo | None:
    for pattern, service in SIGNATURES:
        match = pattern.search(banner)
        if match:
            version = match.groupdict().get("version")
            return {
                "service": service,
                "version": version.decode("ascii", errors="replace") if version else None,
                "banner": banner.decode("utf-8", errors="replace").strip(),
                "source": "signature",
            }
    return None


def identify(host: str, port: int, timeout: float = 2.0) -> ServiceInfo:
    """Identify a service from a read-only banner, probe, or HTTP headers."""
    if not 1 <= port <= 65535:
        raise ValueError(f"port invalide : {port}")
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("le délai doit être strictement positif et fini")

    if port in HTTP_PORTS:
        return _service_from_http(host, port, timeout)

    if port == 6379:
        banner = grab_banner(host, port, probe=READ_ONLY_PROBES["redis"], timeout=timeout)
    else:
        banner = grab_banner(host, port, timeout=timeout)

    if banner:
        identified = _match_signature(banner)
        if identified:
            return identified

    return {
        "service": "unknown",
        "version": None,
        "banner": banner.decode("utf-8", errors="replace").strip(),
        "source": "none",
    }


if __name__ == "__main__":
    from pprint import pprint

    for service_host, service_port in (("web", 80), ("web2", 80), ("cache", 6379)):
        pprint({f"{service_host}:{service_port}": identify(service_host, service_port)})
