"""Identify web technologies from public HTTP response signals."""

import base64
import json
import math
import re
from collections.abc import Mapping
from pathlib import Path
from typing import TypedDict

import mmh3
import requests

UA = {"User-Agent": "miniscan/0.1 (labo pedagogique)"}


class FingerprintResult(TypedDict):
    technos: set[str]
    generator: str | None
    favicon: int | None
    cdn: str | None


HEADER_SIGNATURES = (
    ("server", re.compile(r"nginx", re.IGNORECASE), "nginx"),
    ("server", re.compile(r"apache", re.IGNORECASE), "Apache httpd"),
    ("x-powered-by", re.compile(r"\bphp\b", re.IGNORECASE), "PHP"),
    ("x-powered-by", re.compile(r"express", re.IGNORECASE), "Express (Node.js)"),
    ("x-drupal-cache", re.compile(r".+"), "Drupal"),
    ("x-aspnet-version", re.compile(r".+"), "ASP.NET"),
)
COOKIE_SIGNATURES = (
    (re.compile(r"PHPSESSID", re.IGNORECASE), "PHP"),
    (re.compile(r"JSESSIONID", re.IGNORECASE), "Java"),
    (re.compile(r"wordpress_", re.IGNORECASE), "WordPress"),
    (re.compile(r"laravel_session", re.IGNORECASE), "Laravel"),
    (re.compile(r"(?:^|[,;]\s*)(?:sessionid|csrftoken)\s*=", re.IGNORECASE), "Django"),
)
BODY_SIGNATURES = (
    (re.compile(r"/wp-content/", re.IGNORECASE), "WordPress"),
    (re.compile(r"/_next/static/", re.IGNORECASE), "Next.js"),
    (re.compile(r"/sites/default/", re.IGNORECASE), "Drupal"),
)
GENERATOR_TAG = re.compile(r"<meta\b[^>]*>", re.IGNORECASE)
GENERATOR_NAME = re.compile(r"""\bname\s*=\s*["']generator["']""", re.IGNORECASE)
GENERATOR_CONTENT = re.compile(r"""\bcontent\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
CDN_SIGNATURES = (
    ("cf-ray", re.compile(r".+"), "Cloudflare"),
    ("cf-cache-status", re.compile(r".+"), "Cloudflare"),
    ("server", re.compile(r"cloudflare", re.IGNORECASE), "Cloudflare"),
    ("x-served-by", re.compile(r"\bcache-[a-z0-9-]+\b", re.IGNORECASE), "Fastly"),
    ("x-amz-cf-id", re.compile(r".+"), "Amazon CloudFront"),
    ("x-cache", re.compile(r"fastly", re.IGNORECASE), "Fastly"),
    ("via", re.compile(r".+"), "Reverse proxy"),
)

with Path(__file__).with_name("favicon_signatures.json").open(encoding="utf-8") as file:
    FAVICON_SIGNATURES: dict[int, str] = {
        int(signature["hash"]): signature["technology"] for signature in json.load(file)
    }


def _header(headers: Mapping[str, str], name: str) -> str:
    for key, value in headers.items():
        if key.casefold() == name.casefold():
            return str(value)
    return ""


def _validate_timeout(timeout: float) -> None:
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("le délai doit être strictement positif et fini")


def favicon_hash(base_url: str, timeout: float = 5.0) -> int | None:
    """Return the Shodan-style mmh3 favicon hash, or None if it is unavailable."""
    _validate_timeout(timeout)
    try:
        response = requests.get(
            base_url.rstrip("/") + "/favicon.ico",
            headers=UA,
            timeout=timeout,
            allow_redirects=True,
        )
    except requests.RequestException:
        return None

    if response.status_code != 200 or not response.content:
        return None
    encoded = base64.encodebytes(response.content)
    return mmh3.hash(encoded)


def fingerprint(url: str, timeout: float = 6.0) -> FingerprintResult:
    """Return technology, generator, favicon-hash, and CDN/WAF observations."""
    _validate_timeout(timeout)
    response = requests.get(
        url,
        headers=UA,
        timeout=timeout,
        allow_redirects=True,
    )
    headers = response.headers
    technologies: set[str] = set()

    for name, pattern, technology in HEADER_SIGNATURES:
        if pattern.search(_header(headers, name)):
            technologies.add(technology)

    cookies = _header(headers, "Set-Cookie")
    for pattern, technology in COOKIE_SIGNATURES:
        if pattern.search(cookies):
            technologies.add(technology)

    body = response.text
    generator = _header(headers, "X-Generator").strip() or None
    if generator:
        technologies.add(generator)
    for tag in GENERATOR_TAG.finditer(body):
        if GENERATOR_NAME.search(tag.group()):
            content = GENERATOR_CONTENT.search(tag.group())
            if content:
                html_generator = content.group(1).strip()
                if html_generator:
                    generator = html_generator
                    technologies.add(html_generator)
                break

    for pattern, technology in BODY_SIGNATURES:
        if pattern.search(body):
            technologies.add(technology)

    cdn = None
    for name, pattern, technology in CDN_SIGNATURES:
        if pattern.search(_header(headers, name)):
            cdn = technology
            break

    favicon = favicon_hash(url, timeout=timeout)
    if favicon in FAVICON_SIGNATURES:
        technologies.add(FAVICON_SIGNATURES[favicon])

    return {
        "technos": technologies,
        "generator": generator,
        "favicon": favicon,
        "cdn": cdn,
    }


if __name__ == "__main__":
    from pprint import pprint

    pprint(fingerprint("http://web/"))
