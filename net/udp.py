# miniscan/net/udp.py
# Brique : Sonde UDP (open|filtered) + interface unifiee de sonde.
# A IMPLEMENTER - voir le module 04 du cours
# (le squelette de code et les TODO y sont detailles ; ecris le code toi-meme).

'EOF'
import socket
from .tcp import PortState


def probe_udp(host: str, port: int, payload: bytes = b"", timeout: float = 2.0) -> PortState:
    """
    Sonde un port UDP.
      - des données reviennent            -> OPEN (le service a répondu)
      - ConnectionRefusedError (ICMP 3/3) -> CLOSED (rien n'écoute, erreur active)
      - timeout (silence)                 -> OPEN_FILTERED (on ne peut pas trancher :
                                              soit ouvert mais muet sur ce payload,
                                              soit un firewall a drop le datagramme)
    'payload' : certains services n'envoient une réponse qu'à une requête bien formée.
    """
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(timeout)
        try:
            sock.connect((host, port))
            sock.send(payload)
            try:
                data = sock.recv(4096)
                # Une réponse est arrivée : le service a bien traité notre datagramme.
                return PortState.OPEN
            except ConnectionRefusedError:
                # L'OS a reçu un ICMP "port unreachable" (type 3, code 3) :
                # personne n'écoute sur ce port, réponse claire et négative.
                return PortState.CLOSED
            except (socket.timeout, TimeoutError):
                # Aucune réponse, aucune erreur ICMP non plus. Silence total.
                # Impossible de trancher entre "ouvert mais muet" et "filtré".
                return PortState.OPEN_FILTERED
        except socket.gaierror:
            raise ValueError(f"nom d'hôte non résolu : {host}")


if __name__ == "__main__":
    print(probe_udp("cache", 6379))
'EOF'