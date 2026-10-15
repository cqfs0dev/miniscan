import asyncio
import math
import socket
import threading
import time
from collections.abc import Iterable
from concurrent.futures import ThreadPoolExecutor, as_completed

from miniscan.scan.scanner import (
    DEFAULT_ASYNC_CONCURRENCY,
    DEFAULT_RATE,
    DEFAULT_WORKERS,
    parse_ports,
)
from net.tcp import PortState, probe_tcp


def _validate_options(timeout: float, rate: float, retries: int) -> None:
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("le délai doit être strictement positif et fini")
    if not math.isfinite(rate) or rate <= 0:
        raise ValueError("le débit doit être strictement positif et fini")
    if type(retries) is not int or retries < 0:
        raise ValueError("retries doit être un entier positif ou nul")


class RateLimiter:
    """Pace synchronous operations to no more than ``rate`` starts per second."""

    def __init__(self, rate: float = DEFAULT_RATE):
        if not math.isfinite(rate) or rate <= 0:
            raise ValueError("le débit doit être strictement positif et fini")
        self.min_interval = 1.0 / rate
        self._last = 0.0
        self._lock = threading.Lock()

    def wait(self) -> None:
        with self._lock:
            now = time.monotonic()
            delay = self._last + self.min_interval - now
            if delay > 0:
                time.sleep(delay)
                now = time.monotonic()
            self._last = max(now, self._last)


class _AsyncRateLimiter:
    def __init__(self, rate: float):
        self.min_interval = 1.0 / rate
        self._last = 0.0
        self._lock = asyncio.Lock()

    async def wait(self) -> None:
        async with self._lock:
            now = time.monotonic()
            delay = self._last + self.min_interval - now
            if delay > 0:
                await asyncio.sleep(delay)
                now = time.monotonic()
            self._last = max(now, self._last)


def _probe_with_retries(
    host: str, port: int, timeout: float, retries: int, limiter: RateLimiter
) -> PortState:
    for attempt in range(retries + 1):
        limiter.wait()
        state = probe_tcp(host, port, timeout=timeout)
        if state is not PortState.FILTERED or attempt == retries:
            return state
    raise RuntimeError("sonde TCP terminée sans état de port")


def scan_ports_threaded(
    host: str,
    ports: str | Iterable[int],
    max_workers: int = DEFAULT_WORKERS,
    timeout: float = 1.0,
    rate: float = DEFAULT_RATE,
    retries: int = 1,
) -> dict[int, PortState]:
    """Scan ports using a bounded thread pool and a shared rate limiter."""
    if type(max_workers) is not int or max_workers < 1:
        raise ValueError("max_workers doit être un entier strictement positif")
    _validate_options(timeout, rate, retries)
    parsed_ports = parse_ports(ports)
    limiter = RateLimiter(rate)
    results: dict[int, PortState] = {}

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        futures = {
            pool.submit(_probe_with_retries, host, port, timeout, retries, limiter): port
            for port in parsed_ports
        }
        for future in as_completed(futures):
            port = futures[future]
            try:
                results[port] = future.result()
            except Exception as error:
                raise RuntimeError(f"échec de la sonde TCP pour {host}:{port}") from error
    return results


async def probe_tcp_async(
    host: str, port: int, timeout: float = 1.0
) -> PortState:
    """Probe one TCP port using asyncio streams."""
    if not 1 <= port <= 65535:
        raise ValueError(f"port invalide : {port}")
    if not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("le délai doit être strictement positif et fini")

    try:
        _, writer = await asyncio.wait_for(
            asyncio.open_connection(host, port), timeout=timeout
        )
    except ConnectionRefusedError:
        return PortState.CLOSED
    except socket.gaierror as error:
        raise ValueError(f"nom d'hôte non résolu : {host}") from error
    except (TimeoutError, OSError):
        return PortState.FILTERED

    writer.close()
    try:
        await writer.wait_closed()
    except OSError:
        pass
    return PortState.OPEN


async def scan_ports_async(
    host: str,
    ports: str | Iterable[int],
    concurrency: int = DEFAULT_ASYNC_CONCURRENCY,
    timeout: float = 1.0,
    rate: float = DEFAULT_RATE,
    retries: int = 1,
) -> dict[int, PortState]:
    """Scan ports with bounded asyncio concurrency and request pacing."""
    if type(concurrency) is not int or concurrency < 1:
        raise ValueError("concurrency doit être un entier strictement positif")
    _validate_options(timeout, rate, retries)
    parsed_ports = parse_ports(ports)
    semaphore = asyncio.Semaphore(concurrency)
    limiter = _AsyncRateLimiter(rate)
    results: dict[int, PortState] = {}

    async def worker(port: int) -> None:
        async with semaphore:
            for attempt in range(retries + 1):
                await limiter.wait()
                state = await probe_tcp_async(host, port, timeout=timeout)
                if state is not PortState.FILTERED or attempt == retries:
                    results[port] = state
                    return
        raise RuntimeError(f"sonde TCP terminée sans état pour {host}:{port}")

    tasks = [asyncio.create_task(worker(port)) for port in parsed_ports]
    try:
        await asyncio.gather(*tasks)
    except Exception:
        for task in tasks:
            if not task.done():
                task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise
    return results
