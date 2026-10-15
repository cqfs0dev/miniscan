import asyncio
import socket

import pytest

from miniscan.scan import perf, scanner
from net.tcp import PortState


def test_rate_limiter_paces_operations(monkeypatch):
    now = [10.0]
    sleeps = []

    def sleep(delay):
        sleeps.append(delay)
        now[0] += delay

    monkeypatch.setattr(perf.time, "monotonic", lambda: now[0])
    monkeypatch.setattr(perf.time, "sleep", sleep)
    limiter = perf.RateLimiter(rate=2)

    limiter.wait()
    limiter.wait()
    limiter.wait()

    assert sleeps == [0.5, 0.5]


@pytest.mark.parametrize("rate", [0, -1, float("inf"), float("nan")])
def test_rate_limiter_rejects_invalid_rates(rate):
    with pytest.raises(ValueError, match="débit"):
        perf.RateLimiter(rate)


def test_threaded_scan_retries_filtered_ports(monkeypatch):
    responses = iter([PortState.FILTERED, PortState.OPEN])
    probed = []

    def fake_probe(host, port, timeout):
        probed.append((host, port))
        return next(responses)

    monkeypatch.setattr(perf, "probe_tcp", fake_probe)

    results = perf.scan_ports_threaded(
        "web", [80], max_workers=1, rate=1_000_000
    )

    assert probed == [("web", 80), ("web", 80)]
    assert results == {80: PortState.OPEN}


def test_threaded_scan_surfaces_probe_errors_with_port_context(monkeypatch):
    def fail_probe(*args, **kwargs):
        raise ValueError("invalid target")

    monkeypatch.setattr(perf, "probe_tcp", fail_probe)

    with pytest.raises(RuntimeError, match="web:80") as error:
        perf.scan_ports_threaded("web", [80], max_workers=1, rate=1_000_000)

    assert isinstance(error.value.__cause__, ValueError)


def test_async_probe_maps_refusal_timeout_and_invalid_host(monkeypatch):
    async def refused(*args, **kwargs):
        raise ConnectionRefusedError()

    monkeypatch.setattr(perf.asyncio, "open_connection", refused)
    assert asyncio.run(perf.probe_tcp_async("web", 80)) is PortState.CLOSED

    async def timed_out(*args, **kwargs):
        raise TimeoutError()

    monkeypatch.setattr(perf.asyncio, "open_connection", timed_out)
    assert asyncio.run(perf.probe_tcp_async("web", 80)) is PortState.FILTERED

    async def unresolved(*args, **kwargs):
        raise socket.gaierror()

    monkeypatch.setattr(perf.asyncio, "open_connection", unresolved)
    with pytest.raises(ValueError, match="non résolu"):
        asyncio.run(perf.probe_tcp_async("invalid-host", 80))


def test_async_scan_retries_filtered_ports(monkeypatch):
    responses = iter([PortState.FILTERED, PortState.CLOSED])
    probed = []

    async def fake_probe(host, port, timeout):
        probed.append((host, port))
        return next(responses)

    monkeypatch.setattr(perf, "probe_tcp_async", fake_probe)

    results = asyncio.run(
        perf.scan_ports_async("web", [80], rate=1_000_000, concurrency=1)
    )

    assert probed == [("web", 80), ("web", 80)]
    assert results == {80: PortState.CLOSED}


def test_scan_host_produces_same_results_in_all_modes(monkeypatch):
    monkeypatch.setattr(
        scanner,
        "probe_tcp",
        lambda host, port, timeout: (
            PortState.OPEN if port == 80 else PortState.CLOSED
        ),
    )
    monkeypatch.setattr(
        perf,
        "probe_tcp",
        lambda host, port, timeout: (
            PortState.OPEN if port == 80 else PortState.CLOSED
        ),
    )

    async def fake_async_probe(host, port, timeout):
        return PortState.OPEN if port == 80 else PortState.CLOSED

    monkeypatch.setattr(perf, "probe_tcp_async", fake_async_probe)
    results = [
        scanner.scan_host(
            "web",
            ports=[80, 443],
            randomize=False,
            mode=mode,
            rate=1_000_000,
            retries=0,
        ).ports
        for mode in ("sequential", "threaded", "async")
    ]

    assert results == [
        {80: PortState.OPEN, 443: PortState.CLOSED},
        {80: PortState.OPEN, 443: PortState.CLOSED},
        {80: PortState.OPEN, 443: PortState.CLOSED},
    ]


@pytest.mark.parametrize("mode", ["unknown", "asyncio", ""])
def test_scan_host_rejects_unknown_modes_before_probing(monkeypatch, mode):
    monkeypatch.setattr(
        scanner,
        "probe_tcp",
        lambda *args, **kwargs: pytest.fail("invalid mode must not probe"),
    )

    with pytest.raises(ValueError, match="mode"):
        scanner.scan_host("web", ports=[80], mode=mode)


def test_sequential_scan_retries_filtered_port_by_default(monkeypatch):
    responses = iter([PortState.FILTERED, PortState.OPEN])
    probed = []

    def fake_probe(host, port, timeout):
        probed.append(port)
        return next(responses)

    monkeypatch.setattr(scanner, "probe_tcp", fake_probe)

    result = scanner.scan_host("web", ports=[80], rate=1_000_000)

    assert probed == [80, 80]
    assert result.ports == {80: PortState.OPEN}
