# miniscan/net/targets.py
# Brique : Expansion des cibles : IP, CIDR, noms d'hote (module ipaddress).
# A IMPLEMENTER - voir le module 02 et 05 du cours
# (le squelette de code et les TODO y sont detailles ; ecris le code toi-meme).

import ipaddress

from miniscan.resolve.dns_custom import resolve_a

# Garde-fou : au-delà de ce nombre d'adresses, on refuse d'étendre la cible.
# Bonne pratique technique (pas de scan démesuré par erreur) ET hygiène de
# légalité (voir module 00 : rester dans un périmètre maîtrisé).
MAX_ADDRESSES = 1024


def expand_targets(spec: str) -> list[str]:
    """
    Transforme une spécification de cible en liste d'adresses IP (str).

    Accepte :
      - une IP seule : "192.0.2.10"                -> ["192.0.2.10"]
      - un CIDR       : "192.0.2.0/28"              -> les hôtes utiles (sans réseau ni broadcast)
      - un nom d'hôte : "web"                       -> ses adresses IPv4

    Lève ValueError si le CIDR dépasse MAX_ADDRESSES adresses utiles.
    """
    # TODO 1 : IP seule ?
    try:
        ip = ipaddress.ip_address(spec)
        return [str(ip)]
    except ValueError:
        pass

    # TODO 2 : CIDR ?
    try:
        reseau = ipaddress.ip_network(spec, strict=False)
    except ValueError:
        adresses = resolve_a(spec)
        if not adresses:
            raise ValueError(f"aucune adresse IPv4 trouvée pour '{spec}'")
        if len(adresses) > MAX_ADDRESSES:
            raise ValueError(
                f"Trop d'adresses pour '{spec}' : {len(adresses)} "
                f"(maximum autorisé : {MAX_ADDRESSES})."
            )
        return [str(ipaddress.ip_address(adresse)) for adresse in adresses]

    nombre_hotes = reseau.num_addresses
    if reseau.version == 4 and reseau.prefixlen < 31:
        nombre_hotes -= 2
    elif reseau.version == 6 and reseau.prefixlen < 127:
        nombre_hotes -= 1
    if nombre_hotes > MAX_ADDRESSES:
        raise ValueError(
            f"Plage trop grande : {nombre_hotes} adresses "
            f"(maximum autorisé : {MAX_ADDRESSES})."
        )

    hotes = list(reseau.hosts())

    # Cas particulier /31 et /32 : tous les hôtes du réseau sont utilisables.
    if not hotes:
        hotes = list(reseau)

    return [str(h) for h in hotes]


if __name__ == "__main__":
    print(expand_targets("192.0.2.0/29"))   # attendu : 6 adresses utiles