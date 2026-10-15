# Bilan des modules 09 et 10 — scan TCP

**Modules réalisés :** 09 (13 octobre 2026) et 10 (14 octobre 2026)  
**Environnement de validation :** conteneur `scanner` et hôte `web` du réseau
Docker isolé `172.28.0.0/24`.

> Les scans décrits ici sont actifs. Les commandes réseau sont prévues
> uniquement pour le labo isolé ou une cible dont le périmètre est explicitement
> autorisé. Les durées sont des mesures ponctuelles, pas des performances
> garanties.

## Résumé

- **Module 09 :** réalisation d'un scan TCP `connect` séquentiel, avec état
  conservé par port, parsing de listes et plages, ports ouverts triés et
  filtrage préalable des hôtes via `discover`.
- **Module 10 :** ajout des modes séquentiel, threadé et asyncio ; concurrence
  bornée, plafond de débit commun à 100 sondes/s par défaut, réessai des ports
  `FILTERED` et benchmark comparant les états comme les durées.
- **Validation :** 40 tests réussis, 1 test d'intégration ignoré par défaut ;
  Ruff et `git diff --check` réussis. Les tests réseau live sont séparés et
  doivent être lancés dans le labo.

## Module 09 — scan séquentiel

### Ce qui a été réalisé

`parse_ports` accepte une liste telle que `22,80,443` ou une plage inclusive
comme `1-1000`, valide les bornes `1..65535` et élimine les doublons.
`scan_host` enregistre `OPEN`, `CLOSED` ou `FILTERED` pour chaque port sondé.
`open_ports()` renvoie les seuls ports ouverts, triés par ordre numérique.
`scan_hosts` fait d'abord la découverte et ne scanne que les hôtes retenus ;
`force=True` saute cette découverte, sans supprimer le trafic actif du scan.

| État | Signification |
|---|---|
| `OPEN` | Connexion TCP établie. |
| `CLOSED` | L'hôte a refusé la connexion. |
| `FILTERED` | Aucune réponse concluante avant le timeout ; le port n'est pas nécessairement fermé. |

### Commandes de démo et résultats

Dans le conteneur `scanner`, depuis `/work` :

```bash
nmap -sT -p 22,80,443,8080 web
```

Résultat observé :

```text
PORT     STATE  SERVICE
22/tcp   closed ssh
80/tcp   open   http
443/tcp  closed https
8080/tcp closed http-proxy
```

Lancer le scanner Python sur la même cible :

```bash
python3 -m miniscan.scan.scanner
```

Sortie observée :

```text
web -> ports ouverts : [80]
```

Tester la découverte avant scan :

```bash
python3 -c 'from miniscan.scan.scanner import scan_hosts; print([(r.host, r.open_ports()) for r in scan_hosts(["web"], ports=(80, 443), timeout=0.25, randomize=False)])'
```

Sortie observée :

```text
[('web', [80])]
```

Mesurer les ports 1 à 1000 avec Nmap :

```bash
time nmap -sT -p 1-1000 web
```

Résultat observé : `80/tcp open`, 999 ports fermés ; durée réelle `0,636 s`
(temps interne Nmap : `0,31 s`).

## Module 10 — concurrence et performance

### Ce qui a été réalisé

- `mode="sequential"` : exécution simple, une sonde après l'autre.
- `mode="threaded"` : `ThreadPoolExecutor`, avec `max_workers` configurable.
- `mode="async"` : connexions asyncio, avec le nombre de tâches simultanées
  borné par `concurrency`.
- `rate=100` par défaut : les trois modes limitent les départs à 100 sondes/s.
- `retries=1` par défaut : seul l'état `FILTERED` déclenche un nouvel essai.
- `python3 -m miniscan.scan.benchmark` : compare les états et mesure les modes
  séquentiel, threadés à 50/200/1000 workers et asyncio.

Le scan TCP est I/O-bound : le temps est surtout passé à attendre les réponses.
Les threads peuvent donc aider malgré le GIL, qui est relâché durant les
attentes réseau. La limite de débit réduit cependant le gain lorsque les
réponses arrivent vite. La concurrence et le débit doivent rester modérés et
adaptés à une cible autorisée.

### Commandes de tests

Tests sans trafic réseau :

```bash
python3 -m pytest -q tests/test_scanner.py tests/test_scan_perf.py tests/test_discovery.py
ruff check miniscan/scan/scanner.py miniscan/scan/perf.py miniscan/scan/benchmark.py tests/test_scanner.py tests/test_scan_perf.py tests/test_discovery.py
git diff --check
```

Résultats observés :

```text
40 passed, 1 skipped
All checks passed!
```

Le test ignoré par défaut est le test discovery live. Il ne s'active qu'en
définissant sa variable d'environnement dans le labo :

```bash
MINISCAN_DISCOVERY_LIVE=1 python3 -m pytest -q tests/test_discovery.py
```

### Commande benchmark et résultats

```bash
python3 -m miniscan.scan.benchmark
```

Valeurs par défaut : `web`, ports `1-1000`, débit maximal de 100 sondes/s,
timeouts à 1 seconde, pools threadés de 50, 200 et 1000 workers, asyncio avec
100 tâches simultanées au maximum. Résultats observés lors d'une exécution :

| Mode | Durée | Ports ouverts |
|---|---:|---:|
| Séquentiel | 10,13 s | 1 |
| Threadé, 50 workers | 10,15 s | 1 |
| Threadé, 200 workers | 10,16 s | 1 |
| Threadé, 1 000 workers | 10,28 s | 1 |
| Asyncio, 100 tâches max. | 11,67 s | 1 |

Les résultats des trois modèles étaient identiques : `80/tcp` ouvert. Sur
cette cible, cette mesure ne montre pas d'accélération du scan concurrent :
les connexions refusaient rapidement et le débit était plafonné. Asyncio était
un peu plus lent dans cette exécution. Ces chiffres ne préjugent pas des
résultats sur des ports filtrés avec des timeouts longs.

### Comparaison Nmap des profils de temps

À exécuter uniquement sur `web` dans le labo :

```bash
time nmap -sT -T2 -p 1-1000 web
time nmap -sT -T4 -p 1-1000 web
```

Résultats mesurés :

| Profil | Durée interne Nmap | Durée réelle (`time`) | Résultat |
|---|---:|---:|---|
| `-T2` | 400,73 s | 6 min 40,959 s | 80/tcp ouvert, 999 fermés |
| `-T4` | 0,24 s | 0,337 s | 80/tcp ouvert, 999 fermés |

L'écart provient des profils de timing, mais ces temps sont propres à cette
exécution locale et ne constituent pas une comparaison universelle avec
miniscan.

## Démarrer et arrêter le labo

Depuis WSL, à la racine du dépôt :

```bash
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml up -d --build
docker compose -f labo/docker-compose.yml exec scanner bash
cd /work
pip install -e ".[dev]"
```

Après les essais, quitter le conteneur puis arrêter le labo :

```bash
exit
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml down
```

## Limites et conclusion

Les mesures démontrent surtout que le choix de timing et le débit configuré
influencent le temps d'un scan. Dans le benchmark miniscan, le plafond par
défaut de 100 sondes/s garde une cadence sobre et explique pourquoi ajouter
des threads ou asyncio n'a pas raccourci ce scan de ports répondant
immédiatement. Le cas des timeouts longs peut favoriser la concurrence, mais
doit être mesuré avec les mêmes ports, délais et paramètres, toujours dans le
périmètre autorisé.

Cette implémentation utilise la pile TCP du système (`connect`) et garde un
résultat par port ; elle n'implémente pas le scan stateless à paquets forgés de
masscan.

## Documents détaillés

- [Compte rendu module 09](./RESUME-SCAN-2026-10-13.md)
- [Commandes module 09](./RESUME-SCAN-COMMANDES-2026-10-13.md)
- [Compte rendu module 10](./RESUME-SCAN-CONCURRENCE-2026-10-14.md)
- [Commandes module 10](./RESUME-SCAN-CONCURRENCE-COMMANDES-2026-10-14.md)
