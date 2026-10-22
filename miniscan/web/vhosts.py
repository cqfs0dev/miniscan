"""Bounded virtual-host discovery for the isolated training lab."""

import hashlib
import math
import random
import string
from collections.abc import Iterable
from typing import TypedDict
from urllib.parse import urlsplit

import requests

from miniscan.lab_scope import validate_lab_url
from miniscan.scan.perf import RateLimiter

MAX_CANDIDATES = 500
MAX_RESPONSE_BYTES = 1_048_576
USER_AGENT = "miniscan/0.1 (labo pedagogique)"


class VhostHit(TypedDict):
    hostname: str
    status: int
    size: int


def _validate_label(label: str) -> str:
    value = label.strip().casefold()
    if (
        not value
        or len(value) > 63
        or not value[0].isalnum()
        or not value[-1].isalnum()
        or any(not (character.isalnum() or character == "-") for character in value)
    ):
        raise ValueError(f"label de virtual host invalide : {label!r}")
    return value


def load_wordlist(path: str) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    with open(path, encoding="utf-8") as word_file:
        for line in word_file:
            value = line.strip()
            if not value or value.startswith("#"):
                continue
            label = _validate_label(value)
            if label not in seen:
                labels.append(label)
                seen.add(label)
    return labels


def _fetch_signature(url: str, host_header: str, timeout: float) -> tuple[int, int, str]:
    try:
        response = requests.get(
            url,
            headers={"User-Agent": USER_AGENT, "Host": host_header},
            timeout=timeout,
            allow_redirects=False,
            stream=True,
        )
    except requests.RequestException as error:
        raise RuntimeError(f"échec de la sonde de virtual host {host_header}: {error}") from error
    try:
        content_length = response.headers.get("Content-Length")
        if content_length is not None:
            try:
                declared_size = int(content_length)
            except ValueError as error:
                raise RuntimeError("en-tête Content-Length invalide") from error
            if declared_size < 0 or declared_size > MAX_RESPONSE_BYTES:
                raise RuntimeError("réponse du virtual host supérieure à la limite autorisée")
        body = bytearray()
        for chunk in response.iter_content(chunk_size=65_536):
            body.extend(chunk)
            if len(body) > MAX_RESPONSE_BYTES:
                raise RuntimeError("réponse du virtual host supérieure à la limite autorisée")
        payload = bytes(body)
        return response.status_code, len(payload), hashlib.sha256(payload).hexdigest()
    finally:
        response.close()


def discover_vhosts(
    base_url: str,
    words: Iterable[str],
    *,
    timeout: float = 5.0,
    rate: float = 5.0,
) -> list[VhostHit]:
    """Compare Host-header responses with a random-name baseline and keep differences."""
    base = validate_lab_url(base_url)
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("le délai doit être strictement positif et fini")
    labels = list(dict.fromkeys(_validate_label(word) for word in words))
    if len(labels) > MAX_CANDIDATES:
        raise ValueError(f"wordlist trop volumineuse (maximum {MAX_CANDIDATES})")

    parsed = urlsplit(base)
    base_host = parsed.hostname
    if base_host is None:
        raise ValueError("nom d'hôte de labo absent")
    limiter = RateLimiter(rate)
    random_name = "zz-" + "".join(random.choices(string.ascii_lowercase, k=12))
    limiter.wait()
    baseline = _fetch_signature(base + "/", f"{random_name}.{base_host}", timeout)

    hits: list[VhostHit] = []
    for label in labels:
        hostname = f"{label}.{base_host}"
        limiter.wait()
        status, size, body_hash = _fetch_signature(base + "/", hostname, timeout)
        if (status, size, body_hash) != baseline:
            hits.append({"hostname": hostname, "status": status, "size": size})
    return hits


if __name__ == "__main__":
    from pathlib import Path

    wordlist = Path(__file__).parents[2] / "wordlists" / "subdomains-mini.txt"
    print(discover_vhosts("http://web/", load_wordlist(str(wordlist))))
