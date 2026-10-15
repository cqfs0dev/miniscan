import pytest

from miniscan.scan import scanner
from net.tcp import PortState


def test_scan_result_returns_open_ports_sorted():
    result = scanner.ScanResult(
        host="web",
        ports={
            443: PortState.OPEN,
            80: PortState.OPEN,
            22: PortState.CLOSED,
            8080: PortState.FILTERED,
        },
    )

    assert result.open_ports() == [80, 443]


@pytest.mark.parametrize(
    ("port_spec", "expected"),
    [
        ("80,443,8080", [80, 443, 8080]),
        ("1-4,3,8080-8081", [1, 2, 3, 4, 8080, 8081]),
        ([443, 80, 443], [443, 80]),
    ],
)
def test_parse_ports_accepts_lists_ranges_and_removes_duplicates(port_spec, expected):
    assert scanner.parse_ports(port_spec) == expected


@pytest.mark.parametrize(
    "port_spec",
    ["", "80,,443", "80-22", "abc", "0", "65536", [22, True]],
)
def test_parse_ports_rejects_invalid_input(port_spec):
    with pytest.raises(ValueError):
        scanner.parse_ports(port_spec)


def test_scan_host_records_every_state_in_sequential_order(monkeypatch):
    probes = []
    states = {
        22: PortState.CLOSED,
        80: PortState.OPEN,
        443: PortState.FILTERED,
    }

    def fake_probe(host, port, timeout):
        probes.append((host, port, timeout))
        return states[port]

    monkeypatch.setattr(scanner, "probe_tcp", fake_probe)
    monkeypatch.setattr(scanner.random, "shuffle", lambda ports: ports.reverse())

    result = scanner.scan_host(
        "web", ports="22,80,443", timeout=0.4, randomize=False, retries=0
    )

    assert probes == [("web", 22, 0.4), ("web", 80, 0.4), ("web", 443, 0.4)]
    assert result.ports == states
    assert result.open_ports() == [80]


def test_scan_host_randomizes_copy_of_supplied_ports(monkeypatch):
    ports = [22, 80, 443]
    probed = []

    def fake_probe(host, port, timeout):
        probed.append(port)
        return PortState.CLOSED

    monkeypatch.setattr(scanner, "probe_tcp", fake_probe)
    monkeypatch.setattr(scanner.random, "shuffle", lambda values: values.reverse())

    scanner.scan_host("web", ports=ports, rate=1_000_000)

    assert probed == [443, 80, 22]
    assert ports == [22, 80, 443]


def test_scan_host_rejects_non_positive_timeout():
    with pytest.raises(ValueError, match="délai"):
        scanner.scan_host("web", ports=(80,), timeout=0)


def test_scan_hosts_discovers_before_scanning_and_preserves_target_order(monkeypatch):
    discovered = []
    probed = []

    def fake_discover(hosts, timeout, force):
        discovered.append((hosts, timeout, force))
        return ["web", "db"]

    def fake_probe(host, port, timeout):
        probed.append((host, port))
        return PortState.OPEN

    monkeypatch.setattr(scanner, "discover", fake_discover)
    monkeypatch.setattr(scanner, "probe_tcp", fake_probe)

    results = scanner.scan_hosts(
        ["web", "unreachable", "db"],
        ports="80,443",
        timeout=0.25,
        randomize=False,
        force=True,
        rate=1_000_000,
    )

    assert discovered == [(["web", "unreachable", "db"], 0.25, True)]
    assert [result.host for result in results] == ["web", "db"]
    assert probed == [("web", 80), ("web", 443), ("db", 80), ("db", 443)]
