import random
from collections.abc import Iterable
from dataclasses import dataclass, field

from miniscan.discovery.hosts import discover
from net.tcp import PortState, probe_tcp

TOP_WEB_PORTS = (80, 443, 8080, 8443, 8000, 8888, 3000, 5000)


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


def scan_host(
    host: str,
    ports: str | Iterable[int] = TOP_WEB_PORTS,
    timeout: float = 1.0,
    randomize: bool = True,
) -> ScanResult:
    """Scan a host's TCP ports sequentially and record every result."""
    ports_to_scan = parse_ports(ports)
    if timeout <= 0:
        raise ValueError("le délai doit être strictement positif")
    if randomize:
        random.shuffle(ports_to_scan)

    result = ScanResult(host=host)
    for port in ports_to_scan:
        result.ports[port] = probe_tcp(host, port, timeout=timeout)
    return result


def scan_hosts(
    hosts: list[str],
    ports: str | Iterable[int] = TOP_WEB_PORTS,
    timeout: float = 1.0,
    randomize: bool = True,
    force: bool = False,
) -> list[ScanResult]:
    """Discover the supplied hosts, then scan ports on responsive targets."""
    ports_to_scan = parse_ports(ports)
    live_hosts = discover(hosts, timeout=timeout, force=force)
    return [
        scan_host(host, ports=ports_to_scan, timeout=timeout, randomize=randomize)
        for host in live_hosts
    ]


if __name__ == "__main__":
    result = scan_host("web", ports=(22, 80, 443, 8080, 81))
    print(result.host, "-> ports ouverts :", result.open_ports())
