"""JSON, human-readable, and explicitly opt-in Discord report output."""

import json
import math
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

import requests


def write_json_report(report: dict[str, Any], path: str | Path) -> Path:
    """Write a UTF-8 JSON report to the requested path."""
    destination = Path(path)
    serialized = json.dumps(report, ensure_ascii=False, indent=2, sort_keys=True)
    destination.write_text(serialized + "\n", encoding="utf-8")
    return destination


def render_summary(report: dict[str, Any]) -> str:
    """Render a concise summary without dumping response bodies or secrets."""
    lines = [f"Miniscan — cible : {report.get('target', 'inconnue')}"]
    hosts = report.get("hosts", [])
    if not isinstance(hosts, list):
        raise TypeError("le champ hosts du rapport doit être une liste")
    for host in hosts:
        if not isinstance(host, dict):
            raise TypeError("entrée host invalide dans le rapport")
        ports = host.get("ports", {})
        open_ports = [
            str(port)
            for port, state in ports.items()
            if str(state).casefold() == "open"
        ] if isinstance(ports, dict) else []
        lines.append(
            f"- {host.get('host', 'inconnu')}: ports ouverts "
            f"{', '.join(open_ports) if open_ports else 'aucun'}"
        )
        detections = host.get("detections", [])
        if isinstance(detections, list):
            lines.extend(
                f"  Détection: {finding.get('name', finding.get('template_id', 'inconnue'))} "
                f"[{finding.get('severity', 'inconnue')}]"
                for finding in detections
                if isinstance(finding, dict)
            )
    return "\n".join(lines)


def notify_discord(
    report: dict[str, Any],
    webhook_url: str,
    *,
    timeout: float = 5.0,
) -> None:
    """Send only the text summary to an explicitly supplied Discord webhook."""
    parsed = urlsplit(webhook_url)
    if (
        parsed.scheme != "https"
        or parsed.hostname not in {"discord.com", "discordapp.com"}
        or not parsed.path.startswith("/api/webhooks/")
        or parsed.username
        or parsed.password
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("URL de webhook Discord invalide")
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("le délai doit être strictement positif et fini")
    try:
        response = requests.post(
            webhook_url,
            json={"content": render_summary(report)[:1900]},
            timeout=timeout,
        )
        response.raise_for_status()
    except requests.RequestException as error:
        raise RuntimeError("échec de la notification Discord") from error
