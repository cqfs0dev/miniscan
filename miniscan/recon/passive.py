import json
import logging
import shutil
import subprocess
import time

import requests

logger = logging.getLogger(__name__)
USER_AGENT = "miniscan/0.1 (labo pedagogique)"


def whois_domain(domain: str) -> str:
    """Renvoie la sortie brute de WHOIS pour un domaine."""
    if not domain or domain.strip() != domain or any(char.isspace() for char in domain):
        raise ValueError("le domaine WHOIS est vide ou invalide")
    if shutil.which("whois") is None:
        raise RuntimeError("la commande 'whois' est introuvable")

    try:
        result = subprocess.run(
            ["whois", domain],
            capture_output=True,
            text=True,
            timeout=15,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise TimeoutError(f"la requête WHOIS pour '{domain}' a dépassé 15 secondes") from error

    if result.returncode != 0:
        detail = result.stderr.strip() or f"code de sortie {result.returncode}"
        raise RuntimeError(f"échec WHOIS pour '{domain}': {detail}")
    return result.stdout


def subdomains_from_crtsh(domain: str, timeout: float = 20.0) -> set[str]:
    """
    Interroge crt.sh et renvoie les noms DNS observés dans ses journaux CT.
    Aucune requête n'est envoyée directement au domaine cible.
    """
    normalized_domain = domain.strip().lower().rstrip(".")
    if not normalized_domain or any(char.isspace() for char in normalized_domain):
        raise ValueError("le nom de domaine est vide ou invalide")

    url = f"https://crt.sh/?q=%25.{normalized_domain}&output=json"
    try:
        response = requests.get(
            url,
            headers={"User-Agent": USER_AGENT},
            timeout=timeout,
        )
        response.raise_for_status()
        data = response.json()
    except (requests.RequestException, json.JSONDecodeError) as error:
        logger.warning("impossible de récupérer les journaux CT de crt.sh pour %s: %s", domain, error)
        return set()

    if not isinstance(data, list):
        return set()

    names: set[str] = set()
    for entry in data:
        if not isinstance(entry, dict):
            continue
        name_value = entry.get("name_value")
        if not isinstance(name_value, str):
            continue

        for line in name_value.splitlines():
            name = line.strip().lower().rstrip(".")
            name = name.removeprefix("*.")
            if name and (name == normalized_domain or name.endswith(f".{normalized_domain}")):
                names.add(name)

    return names


def passive_report(domain: str) -> dict[str, str | list[str]]:
    """Assemble un rapport passif JSON-compatible pour un domaine."""
    normalized_domain = domain.strip().lower().rstrip(".")
    whois_output = whois_domain(normalized_domain)
    return {
        "domain": normalized_domain,
        "whois_extrait": whois_output[:2000].strip(),
        "subdomains": sorted(subdomains_from_crtsh(normalized_domain)),
    }


def passive_reports(
    domains: list[str], delay_seconds: float = 1.0
) -> list[dict[str, str | list[str]]]:
    """Collecte plusieurs rapports en ménageant crt.sh entre deux domaines."""
    if delay_seconds < 0:
        raise ValueError("le délai doit être positif ou nul")

    reports = []
    for index, domain in enumerate(domains):
        if index:
            time.sleep(delay_seconds)
        reports.append(passive_report(domain))
    return reports


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Collecte passive WHOIS et Certificate Transparency")
    parser.add_argument("domain", nargs="?", default="example.com")
    parser.add_argument(
        "--report", action="store_true", help="afficher le rapport complet au format JSON"
    )
    arguments = parser.parse_args()
    if arguments.report:
        print(json.dumps(passive_report(arguments.domain), ensure_ascii=False, indent=2))
    else:
        print("\n".join(sorted(subdomains_from_crtsh(arguments.domain))))
