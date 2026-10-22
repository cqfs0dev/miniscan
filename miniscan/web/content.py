"""Rate-limited content inventory for the isolated miniscan training lab."""

import ipaddress
import math
import random
import string
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import TypedDict
from urllib.parse import urlsplit

import requests

from miniscan.scan.perf import RateLimiter

UA = {"User-Agent": "miniscan/0.1 (labo pedagogique)"}
KEEP_CODES = {200, 301, 302, 403}
DEFAULT_RATE = 20.0
DEFAULT_WORKERS = 20
MAX_RECURSIVE_DIRECTORIES = 10
MAX_RESPONSE_BYTES = 1_048_576
MAX_REQUESTS = 5_000


class ContentHit(TypedDict, total=False):
    path: str
    status: int
    size: int
    location: str


def _validate_base_url(base_url: str) -> str:
    parsed = urlsplit(base_url)
    if (
        parsed.scheme not in {"http", "https"}
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("une URL HTTP(S) de base sans identifiants, query ou fragment est requise")

    hostname = parsed.hostname.casefold()
    try:
        address = ipaddress.ip_address(hostname)
    except ValueError:
        if hostname not in {"web", "web2", "localhost"} and not hostname.endswith(".test"):
            raise ValueError("content discovery est limité au labo local (.test, web, web2)")
        if hostname.endswith(".test") and hostname == ".test":
            raise ValueError("nom de labo invalide")
    else:
        if not (address.is_loopback or address in ipaddress.ip_network("172.28.0.0/24")):
            raise ValueError("content discovery est limité à localhost et au sous-réseau du labo")

    return base_url.rstrip("/")


def _validate_timeout(timeout: float) -> None:
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("le délai doit être strictement positif et fini")


def _validate_word(word: str) -> str:
    stripped = word.strip()
    if stripped.startswith(("/", "\\")):
        raise ValueError(f"entrée de wordlist invalide : {word!r}")
    value = stripped.rstrip("/")
    if not value or any(part in {".", ".."} for part in value.split("/")):
        raise ValueError(f"entrée de wordlist invalide : {word!r}")
    if any(character in value for character in ("\\", "?", "#", "\r", "\n")):
        raise ValueError(f"entrée de wordlist invalide : {word!r}")
    return value


def _validate_extension(extension: str) -> str:
    if extension and (
        not extension.startswith(".")
        or "/" in extension
        or "\\" in extension
        or "?" in extension
        or "#" in extension
    ):
        raise ValueError(f"extension invalide : {extension!r}")
    return extension


def load_wordlist(path: str) -> list[str]:
    """Load one word per line, excluding blank lines, comments, and duplicates."""
    words = []
    seen = set()
    with Path(path).open(encoding="utf-8") as word_file:
        for line in word_file:
            entry = line.strip()
            if not entry or entry.startswith("#"):
                continue
            word = _validate_word(entry)
            if word not in seen:
                seen.add(word)
                words.append(word)
    return words


def _response_size(response: requests.Response) -> int:
    content_length = response.headers.get("Content-Length")
    if content_length is not None:
        try:
            size = int(content_length)
        except ValueError as error:
            raise RuntimeError("en-tête Content-Length invalide") from error
        if size < 0:
            raise RuntimeError("en-tête Content-Length invalide")
        if size > MAX_RESPONSE_BYTES:
            raise RuntimeError(
                f"réponse supérieure à la limite d'inventaire de {MAX_RESPONSE_BYTES} octets"
            )
        return size

    size = 0
    for chunk in response.iter_content(chunk_size=65_536):
        size += len(chunk)
        if size > MAX_RESPONSE_BYTES:
            raise RuntimeError(
                f"réponse supérieure à la limite d'inventaire de {MAX_RESPONSE_BYTES} octets"
            )
    return size


def _request(base_url: str, path: str, timeout: float) -> requests.Response:
    url = f"{base_url}/{path.lstrip('/')}"
    try:
        return requests.get(
            url,
            headers=UA,
            timeout=timeout,
            allow_redirects=False,
            stream=True,
        )
    except requests.RequestException as error:
        raise RuntimeError(f"échec de la requête d'inventaire sur {url}: {error}") from error


def baseline_soft404(
    base_url: str,
    timeout: float = 5.0,
    *,
    rate_limiter: RateLimiter | None = None,
) -> tuple[int, int]:
    """Request a random missing path and return its (status, body-size) baseline."""
    base = _validate_base_url(base_url)
    _validate_timeout(timeout)
    random_path = "zz-" + "".join(random.choices(string.ascii_lowercase, k=12))
    (rate_limiter or RateLimiter(DEFAULT_RATE)).wait()
    response = _request(base, random_path, timeout)
    try:
        return response.status_code, _response_size(response)
    finally:
        response.close()


def _candidate_paths(words: list[str], extensions: tuple[str, ...]) -> list[str]:
    paths = []
    for word in words:
        for extension in extensions:
            candidate = f"{word}{extension}"
            paths.append(candidate)
            if not extension and not candidate.endswith("/"):
                paths.append(f"{candidate}/")
    return list(dict.fromkeys(paths))


def _check_path(
    base_url: str,
    path: str,
    timeout: float,
    soft404: tuple[int, int],
    limiter: RateLimiter,
) -> ContentHit | None:
    limiter.wait()
    response = _request(base_url, path, timeout)
    try:
        size = _response_size(response)
        if response.status_code not in KEEP_CODES or (response.status_code, size) == soft404:
            return None
        hit: ContentHit = {
            "path": f"/{path.lstrip('/')}",
            "status": response.status_code,
            "size": size,
        }
        location = response.headers.get("Location")
        if location:
            hit["location"] = location
        return hit
    finally:
        response.close()


def _run_paths(
    base_url: str,
    paths: Iterable[str],
    timeout: float,
    soft404: tuple[int, int],
    limiter: RateLimiter,
    max_workers: int,
) -> list[ContentHit]:
    results = []
    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        pending = {}
        for path in paths:
            future = pool.submit(_check_path, base_url, path, timeout, soft404, limiter)
            pending[future] = path
            if len(pending) >= max_workers * 2:
                for future in as_completed(pending):
                    hit = future.result()
                    if hit is not None:
                        results.append(hit)
                pending.clear()
        for future in as_completed(pending):
            hit = future.result()
            if hit is not None:
                results.append(hit)
    return results


def _relative_directory(base_url: str, location: str) -> str | None:
    base = urlsplit(base_url)
    redirect = urlsplit(location)
    if redirect.netloc and (redirect.scheme, redirect.netloc) != (base.scheme, base.netloc):
        return None
    path = redirect.path
    if not path.startswith("/"):
        return None
    base_path = base.path.rstrip("/")
    if base_path and not (path == base_path or path.startswith(f"{base_path}/")):
        return None
    relative = path[len(base_path) :].strip("/") if base_path else path.strip("/")
    if not relative or any(part in {".", ".."} for part in relative.split("/")):
        return None
    return f"{relative}/"


def discover_content(
    base_url: str,
    words: list[str],
    extensions: Iterable[str] = ("",),
    rate: float = DEFAULT_RATE,
    max_workers: int = DEFAULT_WORKERS,
    timeout: float = 5.0,
    recursive: bool = False,
) -> list[ContentHit]:
    """
    Inventory likely paths with bounded concurrency and soft-404 filtering.

    Optional recursion fuzzes at most ten discovered directories one level deep.
    Targets are limited to the isolated lab names, .test names, loopback, and
    the lab's fixed Docker subnet.
    """
    base = _validate_base_url(base_url)
    _validate_timeout(timeout)
    if not math.isfinite(rate) or rate <= 0:
        raise ValueError("le débit doit être strictement positif et fini")
    if type(max_workers) is not int or max_workers < 1:
        raise ValueError("max_workers doit être un entier strictement positif")

    normalized_words = list(dict.fromkeys(_validate_word(word) for word in words))
    normalized_extensions = tuple(dict.fromkeys(_validate_extension(ext) for ext in extensions))
    if not normalized_words:
        return []
    if not normalized_extensions:
        raise ValueError("au moins une extension est requise")

    candidates = _candidate_paths(normalized_words, normalized_extensions)
    max_requests = 1 + len(candidates) * (
        1 + (MAX_RECURSIVE_DIRECTORIES if recursive else 0)
    )
    if max_requests > MAX_REQUESTS:
        raise ValueError(
            f"configuration trop volumineuse : jusqu'à {max_requests} requêtes "
            f"(limite {MAX_REQUESTS})"
        )

    limiter = RateLimiter(rate)
    soft404 = baseline_soft404(base, timeout=timeout, rate_limiter=limiter)
    hits = _run_paths(base, candidates, timeout, soft404, limiter, max_workers)

    if recursive:
        directories = set()
        for hit in hits:
            path = hit["path"]
            if path.endswith("/"):
                directories.add(path.lstrip("/"))
            location = hit.get("location")
            if location:
                directory = _relative_directory(base, location)
                if directory:
                    directories.add(directory)
        for directory in sorted(directories)[:MAX_RECURSIVE_DIRECTORIES]:
            nested_paths = [f"{directory}{path}" for path in candidates]
            hits.extend(_run_paths(base, nested_paths, timeout, soft404, limiter, max_workers))

    return sorted(hits, key=lambda hit: (hit["path"], hit["status"]))


if __name__ == "__main__":
    wordlist = Path(__file__).parents[2] / "wordlists" / "common-mini.txt"
    for hit in discover_content(
        "http://web/",
        load_wordlist(str(wordlist)),
        extensions=("", ".bak", ".php"),
    ):
        print(hit)
