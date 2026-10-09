import socket
import ssl
from typing import NotRequired, TypedDict
from urllib.parse import urlsplit

import requests

INTERESTING_HEADERS = ("Server", "X-Powered-By", "Content-Type", "Location", "Set-Cookie")


class HTTPProbeResult(TypedDict):
    status: int | None
    headers: dict[str, str]
    final_url: str
    error: NotRequired[str]


def probe_http(
    url: str, method: str = "HEAD", timeout: float = 5.0
) -> HTTPProbeResult:
    """
    Sonde une URL sans suivre les redirections et renvoie statut, en-têtes utiles
    et URL demandée. L'agent utilisateur identifie explicitement miniscan.
    """
    try:
        response = requests.request(
            method,
            url,
            headers={"User-Agent": "miniscan/0.1 (labo pedagogique)"},
            timeout=timeout,
            allow_redirects=False,
        )
    except requests.exceptions.Timeout:
        return {"status": None, "headers": {}, "final_url": url, "error": "timeout"}
    except requests.exceptions.ConnectionError as error:
        return {
            "status": None,
            "headers": {},
            "final_url": url,
            "error": f"connexion: {error}",
        }

    useful_headers = {
        name: response.headers[name]
        for name in INTERESTING_HEADERS
        if name in response.headers
    }
    return {
        "status": response.status_code,
        "headers": useful_headers,
        "final_url": url,
    }


def get_status(url: str, timeout: float = 5.0) -> int | None:
    """Renvoie le code HTTP de l'URL, ou None si la sonde échoue."""
    return probe_http(url, method="HEAD", timeout=timeout)["status"]


def get_certificate_sans(url: str, timeout: float = 5.0) -> list[str]:
    """Ouvre une connexion TLS vérifiée et renvoie les SAN de type DNS."""
    parsed_url = urlsplit(url)
    if parsed_url.scheme != "https" or not parsed_url.hostname:
        raise ValueError("une URL HTTPS avec un nom d'hôte est requise")

    port = parsed_url.port or 443
    context = ssl.create_default_context()
    with (
        socket.create_connection((parsed_url.hostname, port), timeout=timeout) as raw_socket,
        context.wrap_socket(raw_socket, server_hostname=parsed_url.hostname) as tls_socket,
    ):
        certificate = tls_socket.getpeercert()

    return [
        value
        for kind, value in certificate.get("subjectAltName", ())
        if kind == "DNS"
    ]


if __name__ == "__main__":
    from pprint import pprint

    pprint(probe_http("https://maeevick.com/"))
    pprint(probe_http("https://www.maeevick.com/"))
    pprint(probe_http("https://app.maeevick.com/"))
    pprint(probe_http("https://maeevick.github.io/"))
    pprint(probe_http("http://www.maeevick.com/"))
