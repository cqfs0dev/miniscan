import socket
from enum import Enum


class PortState(str, Enum):
    OPEN = "open"
    CLOSED = "closed"
    FILTERED = "filtered"
    OPEN_FILTERED = "open|filtered"


def probe_tcp(host: str, port: int, timeout: float = 1.0) -> PortState:
    """Sonde un port TCP par connect(), sans privilège de paquet brut."""
    if not 1 <= port <= 65535:
        raise ValueError(f"port invalide : {port}")
    if timeout <= 0:
        raise ValueError("le délai doit être strictement positif")

    try:
        with socket.create_connection((host, port), timeout=timeout):
            return PortState.OPEN
    except ConnectionRefusedError:
        return PortState.CLOSED
    except TimeoutError:
        return PortState.FILTERED
    except socket.gaierror as error:
        raise ValueError(f"nom d'hôte non résolu : {host}") from error
