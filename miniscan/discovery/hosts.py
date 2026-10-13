from net.tcp import PortState, probe_tcp

DEFAULT_PING_PORTS = (80, 443, 22)


def is_host_up(
    host: str, ports: tuple[int, ...] = DEFAULT_PING_PORTS, timeout: float = 1.0
) -> bool:
    """
    Retourne True si au moins un port répond ouvert ou fermé.

    False signifie uniquement qu'aucune sonde n'a prouvé la présence de l'hôte ;
    un pare-feu peut filtrer les ports d'une machine pourtant active.
    """
    for port in ports:
        state = probe_tcp(host, port, timeout=timeout)
        if state in (PortState.OPEN, PortState.CLOSED):
            return True
    return False


def discover(
    hosts: list[str], timeout: float = 1.0, force: bool = False
) -> list[str]:
    """
    Renvoie les hôtes répondant aux sondes TCP.

    Avec force=True, saute les sondes et retourne toutes les cibles, comme -Pn.
    À employer uniquement pour des cibles connues et autorisées, qui peuvent
    être actives tout en filtrant les sondes de découverte.
    """
    if force:
        return list(hosts)
    return [host for host in hosts if is_host_up(host, timeout=timeout)]


if __name__ == "__main__":
    from net.targets import expand_targets

    cibles = (
        expand_targets("web")
        + expand_targets("db")
        + ["172.28.0.250"]
    )
    print(discover(cibles))
