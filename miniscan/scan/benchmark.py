import argparse
import time
from collections.abc import Iterable

from miniscan.scan.perf import (
    DEFAULT_ASYNC_CONCURRENCY,
    DEFAULT_RATE,
    DEFAULT_WORKERS,
)
from miniscan.scan.scanner import scan_host
from net.tcp import PortState


def benchmark(
    host: str = "web",
    ports: str = "1-1000",
    rate: float = DEFAULT_RATE,
    timeout: float = 1.0,
    max_workers_values: Iterable[int] = (50, 200, 1000),
    concurrency: int = DEFAULT_ASYNC_CONCURRENCY,
) -> list[tuple[str, float, int]]:
    """Run all scanner modes against one authorized lab host and compare results."""
    rows: list[tuple[str, float, int]] = []
    reference_ports: dict[int, PortState] | None = None
    modes = [("sequential", {})]
    modes.extend(
        (f"threaded-{workers}", {"mode": "threaded", "max_workers": workers})
        for workers in max_workers_values
    )
    modes.append(("async", {"mode": "async", "concurrency": concurrency}))

    for label, options in modes:
        started = time.perf_counter()
        result = scan_host(
            host,
            ports=ports,
            timeout=timeout,
            randomize=False,
            mode=options.pop("mode", "sequential"),
            rate=rate,
            retries=1,
            **options,
        )
        elapsed = time.perf_counter() - started
        if reference_ports is None:
            reference_ports = result.ports
        elif result.ports != reference_ports:
            raise RuntimeError(
                f"résultats incohérents pour le mode {label} sur {host}"
            )
        rows.append((label, elapsed, len(result.open_ports())))
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compare les modes de scan sur une cible autorisée du labo."
    )
    parser.add_argument("--host", default="web", help="hôte autorisé (par défaut: web)")
    parser.add_argument("--ports", default="1-1000", help="ports, ex. 1-1000")
    parser.add_argument("--rate", type=float, default=DEFAULT_RATE, help="sondes/seconde")
    parser.add_argument("--timeout", type=float, default=1.0, help="timeout en secondes")
    parser.add_argument(
        "--workers",
        default=f"{DEFAULT_WORKERS},200,1000",
        help="valeurs max_workers à comparer, séparées par des virgules",
    )
    parser.add_argument(
        "--concurrency",
        type=int,
        default=DEFAULT_ASYNC_CONCURRENCY,
        help="nombre maximal de tâches asyncio actives",
    )
    args = parser.parse_args()
    try:
        workers = [int(value) for value in args.workers.split(",")]
    except ValueError as error:
        parser.error(f"--workers invalide : {error}")
    if not workers or any(worker < 1 for worker in workers):
        parser.error("--workers doit contenir des entiers strictement positifs")

    print(f"Cible: {args.host} | ports: {args.ports} | débit max: {args.rate:g}/s")
    print(f"{'mode':<12} {'durée (s)':>12} {'ports ouverts':>16}")
    for mode, elapsed, open_count in benchmark(
        host=args.host,
        ports=args.ports,
        rate=args.rate,
        timeout=args.timeout,
        max_workers_values=workers,
        concurrency=args.concurrency,
    ):
        print(f"{mode:<12} {elapsed:>12.2f} {open_count:>16}")


if __name__ == "__main__":
    main()
