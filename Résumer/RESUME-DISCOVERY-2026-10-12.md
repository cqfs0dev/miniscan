# Résumé — découverte d'hôtes — 12 octobre 2026

## Objectif

Compléter la brique `discovery/` du module 08 avec un TCP ping sans privilèges,
puis filtrer une liste ou une petite plage de cibles dans le réseau Docker du
labo. Ce travail est actif : les commandes de découverte n'ont été prévues
que pour le labo isolé ou un périmètre explicitement autorisé.

Le déroulé et les commandes sont consignés dans
[RESUME-DISCOVERY-COMMANDES-2026-10-12.md](./RESUME-DISCOVERY-COMMANDES-2026-10-12.md).

## Principe

- Une connexion TCP réussie (`OPEN`) prouve qu'un service répond.
- Un refus immédiat (`CLOSED`) signifie qu'une pile TCP a répondu par RST :
  le port est fermé, mais l'hôte a reçu la sonde et est donc joignable.
- Un timeout (`FILTERED`) ne permet pas de conclure. Un hôte vivant peut
  filtrer toutes les sondes. `False` signifie « pas de preuve de vie reçue »,
  pas « certainement éteint ».
- `-sn` dans nmap effectue une découverte sans scan de ports.
- `-Pn` saute la découverte et traite les hôtes comme actifs ; il s'utilise
  lorsqu'ils sont connus et autorisés mais peuvent ignorer les sondes.
- ICMP, TCP et UDP sont des mécanismes de découverte distincts. L'ARP opère en
  couche 2 sur le réseau local et ne traverse pas les routeurs.

## Modifications

### `net/tcp.py`

- Ajout de `PortState` avec `OPEN`, `CLOSED`, `FILTERED` et conservation de
  `OPEN_FILTERED` pour la compatibilité avec la sonde UDP existante.
- `probe_tcp(host, port, timeout)` ouvre une connexion TCP standard, valide le
  port et le délai, mappe un refus à `CLOSED`, un timeout à `FILTERED`, et
  signale un nom d'hôte non résolu comme erreur.

### `miniscan/discovery/hosts.py`

- `DEFAULT_PING_PORTS` vaut `(80, 443, 22)`.
- `is_host_up` renvoie `True` dès qu'une sonde est ouverte ou franchement
  refusée, et `False` si aucun port ne répond.
- `discover` conserve l'ordre des cibles et filtre les hôtes détectés.
- `force=True` retourne toutes les cibles sans les sonder, analogue au
  comportement de préfiltrage de `-Pn`. Cette option ne rend pas un futur scan
  de ports passif : il produit toujours du trafic.

### `tests/test_discovery.py`

Les tests simulés valident les réponses ouvertes/refusées/filtrées, le
court-circuit au premier signe de vie, l'ordre des résultats, le mode forcé,
la validation des ports TCP et le développement d'un `/28`. Un test
d'intégration activable avec `MINISCAN_DISCOVERY_LIVE=1` teste `web`, les
quatre services attendus et une IP labo libre.

## Résultats attendus du labo

Le réseau défini dans `labo/docker-compose.yml` est `172.28.0.0/24`. Les
services sont :

| Nom | IP prévue | Port de service principal |
|---|---:|---:|
| scanner | `172.28.0.5` | — |
| DNS | `172.28.0.10` | 53 |
| web | `172.28.0.20` | 80 |
| web2 | `172.28.0.21` | 80 |
| cache | `172.28.0.30` | 6379 |
| db | `172.28.0.40` | 5432 |

Les ports par défaut incluent volontairement des ports témoins communs. Même
si Redis ou PostgreSQL n'écoutent pas sur ces ports, un refus TCP depuis le
segment Docker reste une réponse et indique que l'hôte est présent. Le rapport
de commandes documente l'exécution effective des outils dans le conteneur.

## Garde-fou de plage

La découverte réutilise `expand_targets`, qui plafonne le nombre d'adresses
utiles à `MAX_ADDRESSES = 1024`. Le `/28` (`172.28.0.0/28`) développe 14 hôtes
et n'inclut pas `web`; le `/27` développe 30 hôtes et couvre le scanner, DNS,
web, web2 et cache. Utiliser des plages de labo petites et explicitement
autorisées.

## Validation

Les tests unitaires TCP/discovery sont indépendants du réseau ; le test
d'intégration a été activé depuis le conteneur `scanner` lorsque le labo était
actif. **12 tests passent**, Ruff affiche `All checks passed!`, les quatre
services prévus sont détectés et `172.28.0.250` est classée sans preuve de vie.

Le scan nmap `-sn 172.28.0.0/24` a rapporté sept hôtes, en incluant la
passerelle Docker. Les commandes ICMP et `nc` ont répondu pour `web` et `db`.
Les résultats détaillés, notamment les sorties `/28` et `/27`, figurent dans
[DEMO mini scan](../DEMO%20mini%20scan.md).

## Liens utiles

- [Journal de progression](../JOURNAL.md)
- [Bilan des deux premières semaines](./BILAN-DEUX-SEMAINES.md)
- [Guide de commandes du module 08](./RESUME-DISCOVERY-COMMANDES-2026-10-12.md)
