# miniscan/net/targets.py
# Brique : Expansion des cibles : IP, CIDR, noms d'hote (module ipaddress).
# A IMPLEMENTER - voir le module 02 et 05 du cours
# (le squelette de code et les TODO y sont detailles ; ecris le code toi-meme).

import ipaddress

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
      - un nom d'hôte : "web"                       -> lève NotImplementedError (module 05)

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
        # TODO 3 : ni une IP ni un CIDR -> probablement un nom d'hôte
        raise NotImplementedError(
            f"'{spec}' ressemble à un nom d'hôte : la résolution DNS "
            "sera branchée au module 05."
        )

    hotes = list(reseau.hosts())

    # Cas particulier /31 et /32 : pas de réseau/broadcast distincts,
    # .hosts() peut renvoyer une liste vide ou incomplète selon les versions.
    if not hotes:
        hotes = list(reseau)

    if len(hotes) > MAX_ADDRESSES:
        raise ValueError(
            f"Plage trop grande : {len(hotes)} adresses "
            f"(maximum autorisé : {MAX_ADDRESSES})."
        )

    return [str(h) for h in hotes]


if __name__ == "__main__":
    print(expand_targets("192.0.2.0/29"))   # attendu : 6 adresses utiles