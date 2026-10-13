# Module 09 — scan de ports TCP

**Date : 13 octobre 2026**
**Périmètre :** scan TCP connect séquentiel, exécuté uniquement contre les
services du labo Docker isolé.

## Objectifs

- Distinguer les états `OPEN`, `CLOSED` et `FILTERED` d'une sonde TCP.
- Enregistrer l'état de chaque port sondé et présenter les ports ouverts dans
  l'ordre numérique.
- Accepter des ports individuels ou des plages comme `22,80,443` et `1-1000`.
- Découvrir les hôtes répondants avant de lancer leur scan, sauf si le mode
  explicite `force=True` est demandé.
- Écrire des tests qui simulent le réseau au lieu de dépendre d'un hôte externe.

## Fonctionnement implémenté

`parse_ports` valide une liste d'entiers ou une expression séparée par des
virgules, développe les plages inclusives et élimine les doublons tout en
conservant leur ordre. Les ports autorisés sont compris entre 1 et 65535.
Une entrée vide, une plage inversée ou une valeur hors limites déclenche une
`ValueError`.

`scan_host` appelle `probe_tcp` pour chaque port l'un après l'autre et garde
tous les résultats dans `ScanResult.ports`. L'ordre est randomisé par défaut,
comme les scans de ports usuels, et peut être désactivé pour rendre l'ordre
prévisible. `open_ports()` ne retourne que les ports `OPEN`, triés par ordre
croissant.

`scan_hosts` applique `discover` aux cibles fournies, puis lance un scan de
ports sur les hôtes retenus. `force=True` saute la découverte mais ne rend pas
le scan passif : les connexions TCP restent du trafic actif.

| État | Interprétation de la sonde TCP connect |
|---|---|
| `OPEN` | La connexion TCP s'est établie. |
| `CLOSED` | L'hôte a répondu par un refus de connexion. |
| `FILTERED` | La sonde a expiré sans réponse concluante. |

Un timeout ne prouve pas qu'un port est fermé. Pare-feu, routage et perte de
paquets peuvent produire le même symptôme. Un scan connect complète le handshake
TCP et peut être enregistré par la cible.

## Vérifications et résultats

Les tests unitaires de `tests/test_scanner.py` remplacent `probe_tcp` et
`discover` par des doublures : ils n'envoient aucun paquet réseau. Ils vérifient
le parsing, le tri des ports ouverts, les états retournés, le caractère
séquentiel, l'ordre configurable ainsi que la découverte avant le scan.

Résultats de validation dans le conteneur scanner :

- Tests unitaires scanner + découverte : **26 passed, 1 skipped**. Le test
  ignoré est l'intégration discovery, activée séparément ci-dessous.
- Tests discovery avec `MINISCAN_DISCOVERY_LIVE=1` : **12 passed**.
- Ruff : **All checks passed!**
- `scan_host("web", ports="22,80,443,8080", randomize=False)` a retourné
  `80: OPEN`, `22: CLOSED`, `443: CLOSED`, `8080: CLOSED`.
- `scan_hosts(["web"], ports=(80, 443))` a retenu `web` et retourné le port
  ouvert `[80]`.
- Nmap `-sT -p 1-1000 web` a trouvé `80/tcp open` et 999 ports TCP fermés ;
  durée mesurée : **0,636 s** (temps interne Nmap : 0,31 s), sur cette seule
  exécution locale.

Ces mesures décrivent uniquement le labo exécuté ; elles varient avec la
machine, le réseau, les services et leurs timeouts.

## Limites et sécurité

- N'exécuter les scans actifs que sur les cibles autorisées et dans le périmètre
  défini.
- Limiter les plages de ports et ajuster le timeout au réseau du labo.
- `FILTERED` veut dire « aucune réponse concluante », et non « fermé » ou « hôte
  absent ».
- Les scans SYN, FIN, NULL, Xmas et ACK sont des techniques théoriques dans cet
  exercice ; cette implémentation n'émet que des connexions TCP `connect()`.

Voir [le guide des commandes du module](./RESUME-SCAN-COMMANDES-2026-10-13.md)
pour les commandes reproductibles.
