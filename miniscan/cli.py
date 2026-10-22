# miniscan/cli.py
import argparse
import logging
import os
from pathlib import Path
from typing import Any

from miniscan.detect.engine import scan_templates
from miniscan.lab_scope import is_lab_host
from miniscan.output.report import notify_discord, render_summary, write_json_report
from miniscan.scan.scanner import ScanResult, scan_hosts
from miniscan.web.content import discover_content, load_wordlist
from net.targets import expand_targets

logger = logging.getLogger("miniscan")


def _serialize_host(result: ScanResult) -> dict[str, Any]:
    return {
        "host": result.host,
        "ports": {str(port): state.name for port, state in sorted(result.ports.items())},
        "services": result.services,
        "web_fingerprints": {
            str(port): {
                **fingerprint,
                "technos": sorted(fingerprint["technos"]),
            }
            for port, fingerprint in result.web_fingerprints.items()
        },
        "content": [],
        "detections": [],
    }


def run_scan(args: argparse.Namespace) -> dict[str, Any]:
    """Run the bounded lab pipeline and write a JSON report."""
    if not args.target or not args.target.strip():
        raise ValueError("une cible est requise")
    target = args.target.strip()
    if not is_lab_host(target):
        raise ValueError("la CLI est limitée aux noms et adresses du labo")
    resolved_targets = expand_targets(target)
    if not resolved_targets or any(not is_lab_host(host) for host in resolved_targets):
        raise ValueError("la cible doit résoudre uniquement vers des adresses du labo")
    if args.verbose:
        logging.basicConfig(level=logging.INFO)
    hosts = scan_hosts(
        resolved_targets,
        ports=args.ports,
        timeout=args.timeout,
        randomize=False,
        rate=args.rate,
        retries=0,
        identify_open_ports=True,
        fingerprint_web=args.web,
    )
    report: dict[str, Any] = {
        "target": target,
        "passive_recon": {
            "status": "skipped",
            "reason": "la cible est confinée au labo local",
        },
        "hosts": [_serialize_host(result) for result in hosts],
    }
    if args.web:
        wordlist_path = Path(__file__).parents[1] / "wordlists" / "common-mini.txt"
        words = load_wordlist(str(wordlist_path))
        for host_result, host_report in zip(hosts, report["hosts"], strict=True):
            for port, service in host_result.services.items():
                if service["service"] not in {"http", "https", "nginx", "apache", "iis"}:
                    continue
                scheme = "https" if port in {443, 8443} or service["service"] == "https" else "http"
                base_url = f"{scheme}://{host_result.host}:{port}/"
                host_report["content"] = discover_content(
                    base_url,
                    words,
                    rate=args.rate,
                    max_workers=5,
                )
                host_report["detections"] = scan_templates(base_url)
                break
    report["summary"] = render_summary(report)
    write_json_report(report, args.report)
    print(report["summary"])
    webhook = os.environ.get("MINISCAN_DISCORD_WEBHOOK")
    if webhook:
        notify_discord(report, webhook)
        logger.info("Résumé envoyé à Discord.")
    return report

def main():
    parser = argparse.ArgumentParser(
        prog="miniscan",
        description="Scanner de reconnaissance educatif - usage autorise uniquement (voir DISCLAIMER.md)",
    )
    sub = parser.add_subparsers(dest="commande")
    s = sub.add_parser("scan", help="lance un scan orchestre")
    s.add_argument("--target", required=True, help="cible autorisee (labo par defaut)")
    s.add_argument("--web", action="store_true", help="active l'enumeration web")
    s.add_argument("--report", default="rapport.json", help="chemin du rapport JSON")
    s.add_argument("--rate", type=float, default=20.0, help="debit modere par defaut")
    s.add_argument("--ports", default="80,443", help="ports TCP à vérifier dans le labo")
    s.add_argument("--timeout", type=float, default=1.0, help="délai par sonde")
    s.add_argument("--verbose", action="store_true", help="logs detailles")
    s.set_defaults(func=run_scan)

    args = parser.parse_args()
    if not getattr(args, "func", None):
        parser.print_help()
        return
    try:
        args.func(args)
    except (OSError, RuntimeError, ValueError) as error:
        parser.exit(2, f"miniscan: erreur: {error}\n")

if __name__ == "__main__":
    main()
