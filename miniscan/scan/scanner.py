import math
import random
from collections.abc import Iterable
from dataclasses import dataclass, field

from miniscan.discovery.hosts import discover
from net.tcp import PortState, probe_tcp

TOP_WEB_PORTS = (80, 443, 8080, 8443, 8000, 8888, 3000, 5000)
DEFAULT_RATE = 100.0
DEFAULT_WORKERS = 50
DEFAULT_ASYNC_CONCURRENCY = 100


@dataclass
class ScanResult:
    host: str
    ports: dict[int, PortState] = field(default_factory=dict)

    def open_ports(self) -> list[int]:
        """Return the open TCP ports in ascending order."""
        return sorted(port for port, state in self.ports.items() if state is PortState.OPEN)


def parse_ports(ports: str | Iterable[int]) -> list[int]:
    """
    Parse a comma-separated port list/range, or validate an iterable of ports.

    Examples: "22,80,443" and "1-1000,8080".
    """
    if isinstance(ports, str):
        if not ports.strip():
            raise ValueError("la liste de ports ne peut pas être vide")
        parsed: list[int] = []
        for item in ports.split(","):
            item = item.strip()
            if not item:
                raise ValueError("élément de port vide")
            if "-" in item:
                if item.count("-") != 1:
                    raise ValueError(f"plage de ports invalide : {item}")
                start_text, end_text = (part.strip() for part in item.split("-", 1))
                if not start_text.isdecimal() or not end_text.isdecimal():
                    raise ValueError(f"plage de ports invalide : {item}")
                start, end = int(start_text), int(end_text)
                if start > end:
                    raise ValueError(f"début de plage supérieur à la fin : {item}")
                parsed.extend(range(start, end + 1))
            else:
                if not item.isdecimal():
                    raise ValueError(f"port invalide : {item}")
                parsed.append(int(item))
    else:
        parsed = list(ports)
        if any(type(port) is not int for port in parsed):
            raise ValueError("les ports doivent être des entiers")

    if not parsed:
        raise ValueError("la liste de ports ne peut pas être vide")
    if any(not 1 <= port <= 65535 for port in parsed):
        raise ValueError("les ports doivent être compris entre 1 et 65535")

    return list(dict.fromkeys(parsed))


def _validate_scan_options(
    timeout: float,
    mode: str,
    max_workers: int,
    concurrency: int,
    rate: float,
    retries: int,
) -> None:
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("le délai doit être strictement positif et fini")
    if mode not in {"sequential", "threaded", "async"}:
        raise ValueError(f"mode de scan inconnu : {mode}")
    if type(retries) is not int or retries < 0:
        raise ValueError("retries doit être un entier positif ou nul")
    if mode == "threaded" and (type(max_workers) is not int or max_workers < 1):
        raise ValueError("max_workers doit être un entier strictement positif")
    if mode == "async" and (type(concurrency) is not int or concurrency < 1):
        raise ValueError("concurrency doit être un entier strictement positif")
    from miniscan.scan.perf import RateLimiter

    RateLimiter(rate)


def scan_host(
    host: str,
    ports: str | Iterable[int] = TOP_WEB_PORTS,
    timeout: float = 1.0,
    randomize: bool = True,
    mode: str = "sequential",
    max_workers: int = DEFAULT_WORKERS,
    concurrency: int = DEFAULT_ASYNC_CONCURRENCY,
    rate: float = DEFAULT_RATE,
    retries: int = 1,
) -> ScanResult:
    """Scan TCP ports in sequential, threaded, or asyncio mode."""
    ports_to_scan = parse_ports(ports)
    _validate_scan_options(timeout, mode, max_workers, concurrency, rate, retries)
    if randomize:
        random.shuffle(ports_to_scan)

    if mode == "sequential":
        from miniscan.scan.perf import RateLimiter

        limiter = RateLimiter(rate)
        results = {}
        for port in ports_to_scan:
            for attempt in range(retries + 1):
                limiter.wait()
                state = probe_tcp(host, port, timeout=timeout)
                if state is not PortState.FILTERED or attempt == retries:
                    results[port] = state
                    break
    elif mode == "threaded":
        from miniscan.scan.perf import scan_ports_threaded

        results = scan_ports_threaded(
            host,
            ports_to_scan,
            max_workers=max_workers,
            timeout=timeout,
            rate=rate,
            retries=retries,
        )
    else:
        import asyncio

        from miniscan.scan.perf import scan_ports_async

        results = asyncio.run(
            scan_ports_async(
                host,
                ports_to_scan,
                concurrency=concurrency,
                timeout=timeout,
                rate=rate,
                retries=retries,
            )
        )
    return ScanResult(host=host, ports=results)


def scan_hosts(
    hosts: list[str],
    ports: str | Iterable[int] = TOP_WEB_PORTS,
    timeout: float = 1.0,
    randomize: bool = True,
    force: bool = False,
    mode: str = "sequential",
    max_workers: int = DEFAULT_WORKERS,
    concurrency: int = DEFAULT_ASYNC_CONCURRENCY,
    rate: float = DEFAULT_RATE,
    retries: int = 1,
) -> list[ScanResult]:
    """Discover the supplied hosts, then scan ports on responsive targets."""
    ports_to_scan = parse_ports(ports)
    _validate_scan_options(timeout, mode, max_workers, concurrency, rate, retries)
    live_hosts = discover(hosts, timeout=timeout, force=force)
    return [
        scan_host(
            host,
            ports=ports_to_scan,
            timeout=timeout,
            randomize=randomize,
            mode=mode,
            max_workers=max_workers,
            concurrency=concurrency,
            rate=rate,
            retries=retries,
        )
        for host in live_hosts
    ]


if __name__ == "__main__":
    result = scan_host("web", ports=(22, 80, 443, 8080, 81))
    print(result.host, "-> ports ouverts :", result.open_ports())
