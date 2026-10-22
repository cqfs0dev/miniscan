"""Lab-scoped DNS subdomain discovery with wildcard filtering."""

import math
import random
import string
from pathlib import Path
from typing import TypedDict

import dns.resolver

from miniscan.lab_scope import validate_lab_host
from miniscan.recon.passive import subdomains_from_crtsh
from miniscan.scan.perf import RateLimiter

MAX_SUBDOMAINS = 500


class SubdomainHit(TypedDict):
    hostname: str
    addresses: list[str]
    source: str


def _validate_label(word: str) -> str:
    value = word.strip().casefold()
    if not value:
        return ""
    if (
        len(value) > 63
        or not value[0].isalnum()
        or not value[-1].isalnum()
        or any(not (character.isalnum() or character == "-") for character in value)
    ):
        raise ValueError(f"label de sous-domaine invalide : {word!r}")
    return value


def load_wordlist(path: str) -> list[str]:
    labels: list[str] = []
    seen: set[str] = set()
    with Path(path).open(encoding="utf-8") as word_file:
        for line in word_file:
            value = line.strip()
            if not value or value.startswith("#"):
                continue
            label = _validate_label(value)
            if label not in seen:
                labels.append(label)
                seen.add(label)
    return labels


def _resolve_a(name: str, timeout: float, nameservers: list[str] | None) -> list[str]:
    resolver = dns.resolver.Resolver()
    resolver.lifetime = timeout
    if nameservers is not None:
        resolver.nameservers = nameservers
    try:
        return sorted({answer.address for answer in resolver.resolve(name, "A")})
    except (dns.resolver.NXDOMAIN, dns.resolver.NoAnswer):
        return []
    except dns.exception.DNSException as error:
        raise RuntimeError(f"échec de résolution DNS pour {name}: {error}") from error


def enumerate_subdomains(
    domain: str,
    words: list[str],
    *,
    timeout: float = 2.0,
    rate: float = 5.0,
    nameservers: list[str] | None = None,
    include_passive: bool = False,
) -> list[SubdomainHit]:
    """Resolve wordlist candidates under a lab .test zone and omit wildcard hits."""
    base = validate_lab_host(domain)
    if not base.endswith(".test"):
        raise ValueError("l'énumération DNS exige une zone de labo se terminant par .test")
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("le délai doit être strictement positif et fini")
    if len(words) > MAX_SUBDOMAINS:
        raise ValueError(f"wordlist trop volumineuse (maximum {MAX_SUBDOMAINS})")
    limiter = RateLimiter(rate)
    labels = list(dict.fromkeys(label for word in words if (label := _validate_label(word))))

    passive_names: set[str] = set()
    if include_passive:
        passive_names = {
            name
            for name in subdomains_from_crtsh(base)
            if name.endswith(f".{base}") and name != base
        }
    candidates = {f"{label}.{base}": "wordlist" for label in labels}
    candidates.update({name: "passive" for name in passive_names})

    random_label = "zz-" + "".join(random.choices(string.ascii_lowercase, k=12))
    limiter.wait()
    wildcard_addresses = set(_resolve_a(f"{random_label}.{base}", timeout, nameservers))

    hits: list[SubdomainHit] = []
    for hostname, source in sorted(candidates.items()):
        limiter.wait()
        addresses = _resolve_a(hostname, timeout, nameservers)
        if not addresses or (wildcard_addresses and set(addresses) == wildcard_addresses):
            continue
        hits.append({"hostname": hostname, "addresses": addresses, "source": source})
    return hits


if __name__ == "__main__":
    wordlist = Path(__file__).parents[2] / "wordlists" / "subdomains-mini.txt"
    print(
        enumerate_subdomains(
            "labo.test",
            load_wordlist(str(wordlist)),
            nameservers=["172.28.0.10"],
        )
    )
