import socket


def http_head_raw(host: str, port: int = 80, path: str = "/", timeout: float = 3.0) -> str:
    """
    Envoie une requête HTTP/1.0 minimale via une socket et renvoie la réponse brute.
    """
    if not path.startswith("/") or "\r" in path or "\n" in path:
        raise ValueError("le chemin HTTP doit commencer par '/' et ne contenir aucun retour ligne")
    if "\r" in host or "\n" in host:
        raise ValueError("le nom d'hôte ne peut pas contenir de retour ligne")

    request = f"HEAD {path} HTTP/1.0\r\nHost: {host}\r\n\r\n"
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(timeout)
        sock.connect((host, port))
        sock.sendall(request.encode("ascii"))

        response = bytearray()
        while True:
            chunk = sock.recv(4096)
            if not chunk:
                break
            response.extend(chunk)

    return response.decode("iso-8859-1")


if __name__ == "__main__":
    print(http_head_raw("maeevick.com"))
    print(http_head_raw("www.maeevick.com"))
    print(http_head_raw("maeevick.github.io"))
