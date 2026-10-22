"""Scope checks shared by active modules: only the isolated training lab."""

import ipaddress
import socket
from urllib.parse import urlsplit

LAB_NETWORK = ipaddress.ip_network("172.28.0.0/24")
LAB_NAMES = frozenset({"web", "web2", "localhost"})


def is_lab_host(host: str) -> bool:
    normalized = host.casefold().rstrip(".")
    if normalized in LAB_NAMES or normalized.endswith(".test"):
        return True
    try:
        address = ipaddress.ip_address(normalized)
    except ValueError:
        return False
    return address.is_loopback or address in LAB_NETWORK


def validate_lab_host(host: str) -> str:
    normalized = host.casefold().rstrip(".")
    if not is_lab_host(normalized):
        raise ValueError("les sondes actives sont limitées aux cibles du labo")
    return normalized


def validate_lab_url(url: str) -> str:
    parsed = urlsplit(url)
    if (
        parsed.scheme not in {"http", "https"}
        or parsed.hostname is None
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("une URL HTTP(S) de labo sans identifiants est requise")
    validate_lab_host(parsed.hostname)
    try:
        resolved = {
            ipaddress.ip_address(result[4][0])
            for result in socket.getaddrinfo(parsed.hostname, parsed.port, type=socket.SOCK_STREAM)
        }
    except (OSError, ValueError) as error:
        raise ValueError("nom d'hôte de labo impossible à résoudre") from error
    if not resolved or any(
        not (address.is_loopback or address in LAB_NETWORK) for address in resolved
    ):
        raise ValueError("le nom d'hôte doit résoudre uniquement vers des adresses du labo")
    return url.rstrip("/")
