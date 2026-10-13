import os

import pytest

from miniscan.discovery import hosts
from net import tcp
from net.targets import expand_targets


@pytest.mark.parametrize("state", [tcp.PortState.OPEN, tcp.PortState.CLOSED])
def test_is_host_up_accepts_open_or_closed_as_proof_of_life(monkeypatch, state):
    probes = []

    def fake_probe(host, port, timeout):
        probes.append((host, port, timeout))
        return state

    monkeypatch.setattr(hosts, "probe_tcp", fake_probe)

    assert hosts.is_host_up("web", ports=(80, 443), timeout=0.25) is True
    assert probes == [("web", 80, 0.25)]


def test_is_host_up_returns_false_if_all_ports_are_filtered(monkeypatch):
    monkeypatch.setattr(
        hosts, "probe_tcp", lambda host, port, timeout: tcp.PortState.FILTERED
    )

    assert hosts.is_host_up("172.28.0.250", ports=(80, 443)) is False


def test_discover_filters_hosts_in_input_order(monkeypatch):
    monkeypatch.setattr(
        hosts,
        "is_host_up",
        lambda host, timeout: host in {"web", "db"},
    )

    assert hosts.discover(["web", "absent", "db"], timeout=0.5) == ["web", "db"]


def test_discover_force_returns_every_target_without_probing(monkeypatch):
    def unexpected_probe(*args, **kwargs):
        pytest.fail("force mode must skip host probes")

    monkeypatch.setattr(hosts, "is_host_up", unexpected_probe)
    targets = ["web", "172.28.0.250"]

    assert hosts.discover(targets, force=True) == targets


def test_discover_accepts_a_guarded_cidr():
    targets = expand_targets("172.28.0.0/28")

    assert len(targets) == 14
    assert all("/" not in target for target in targets)


def test_probe_tcp_reports_open(monkeypatch):
    class FakeSocket:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    captured = {}

    def create_connection(address, timeout):
        captured.update(address=address, timeout=timeout)
        return FakeSocket()

    monkeypatch.setattr(tcp.socket, "create_connection", create_connection)

    assert tcp.probe_tcp("web", 80, timeout=0.75) is tcp.PortState.OPEN
    assert captured == {"address": ("web", 80), "timeout": 0.75}


def test_probe_tcp_maps_refusal_and_timeout(monkeypatch):
    def refused(*args, **kwargs):
        raise ConnectionRefusedError()

    monkeypatch.setattr(tcp.socket, "create_connection", refused)
    assert tcp.probe_tcp("web", 80) is tcp.PortState.CLOSED

    def timed_out(*args, **kwargs):
        raise TimeoutError()

    monkeypatch.setattr(tcp.socket, "create_connection", timed_out)
    assert tcp.probe_tcp("web", 80) is tcp.PortState.FILTERED


def test_port_state_keeps_udp_open_filtered_state():
    assert tcp.PortState.OPEN_FILTERED.value == "open|filtered"


@pytest.mark.parametrize("port", [0, 65536])
def test_probe_tcp_rejects_invalid_ports(port):
    with pytest.raises(ValueError, match="port invalide"):
        tcp.probe_tcp("web", port)


@pytest.mark.skipif(
    os.environ.get("MINISCAN_DISCOVERY_LIVE") != "1",
    reason="définir MINISCAN_DISCOVERY_LIVE=1 dans le conteneur du labo",
)
def test_discover_live_labo_services_and_unused_lab_address():
    assert hosts.is_host_up("web") is True
    assert hosts.is_host_up("172.28.0.250", ports=(80,), timeout=0.25) is False
    assert set(hosts.discover(["web", "web2", "cache", "db"])) == {
        "web",
        "web2",
        "cache",
        "db",
    }
