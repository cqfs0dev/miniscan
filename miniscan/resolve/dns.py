import dns.resolver
import dns.reversename

RECORD_TYPES = ("A", "AAAA", "CNAME", "NS", "MX", "TXT")


def resolve_records(name: str, rtypes=RECORD_TYPES, timeout: float = 3.0) -> dict[str, list[str]]:
    """
    Interroge plusieurs types d'enregistrements pour un nom et renvoie
    un dictionnaire {type: [valeurs]}. Les types absents sont renvoyés vides.
    """
    resolver = dns.resolver.Resolver()
    resolver.lifetime = timeout
    results: dict[str, list[str]] = {}

    for rtype in rtypes:
        try:
            answers = resolver.resolve(name, rtype)
            # Chaque "answer" est un objet dnspython ; str() donne sa forme texte
            # (ex: une IP pour A, un nom pour CNAME/NS/MX, le contenu pour TXT).
            results[rtype] = [str(rdata) for rdata in answers]
        except dns.resolver.NoAnswer:
            # Le domaine existe mais n'a pas d'enregistrement de ce type.
            results[rtype] = []
        except dns.resolver.NXDOMAIN:
            # Le nom n'existe pas DU TOUT : on arrête et on remonte une
            # erreur claire plutôt qu'un dict de listes vides trompeur.
            raise ValueError(f"le domaine '{name}' n'existe pas (NXDOMAIN)")

    return results


def resolve_a(name: str) -> list[str]:
    """Raccourci : uniquement les adresses IPv4 (utile pour expand_targets)."""
    records = resolve_records(name, rtypes=("A",))
    return records.get("A", [])


def reverse(
    ip: str, timeout: float = 3.0, nameservers: list[str] | None = None
) -> list[str]:
    """Résolution inverse (PTR) : renvoie le ou les noms associés à une IP."""
    resolver = dns.resolver.Resolver()
    resolver.lifetime = timeout
    if nameservers is not None:
        resolver.nameservers = nameservers
    try:
        rev_name = dns.reversename.from_address(ip)
        answers = resolver.resolve(rev_name, "PTR")
        return [str(rdata) for rdata in answers]
    except dns.resolver.NXDOMAIN:
        return []
    except dns.resolver.NoAnswer:
        return []


if __name__ == "__main__":
    from pprint import pprint

    for domain in ("example.com", "github.com", "cloudflare.com"):
        print(f"\n{domain}")
        pprint(resolve_records(domain, rtypes=("A", "CNAME", "TXT")))

    print("\nPTR pour 8.8.8.8")
    pprint(reverse("8.8.8.8", nameservers=["8.8.8.8"]))
