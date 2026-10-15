# Démonstration miniscan — découverte d'hôtes

**Date de validation : 12–14 octobre 2026**
**Environnement :** réseau Docker isolé `172.28.0.0/24`
**But :** montrer la découverte d'hôtes puis un scan TCP connect avec nmap et
les briques `miniscan.discovery` et `miniscan.scan`.

> Toutes les sondes ci-dessous sont du trafic actif. Pour la démonstration,
> les exécuter uniquement dans le labo fourni, jamais sur un réseau tiers sans
> autorisation explicite.

## 1. Préparer l'environnement

Dans un terminal WSL, à la racine du dépôt :

```bash
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml up -d --build
docker compose -f labo/docker-compose.yml ps
docker compose -f labo/docker-compose.yml exec scanner bash
cd /work
```

Les conteneurs doivent être `Up`. Le scanner est prévu en `172.28.0.5/24`.
Pour confirmer l'adresse :

```bash
ip -brief addr
```

Sortie observée :

```text
lo               UNKNOWN        127.0.0.1/8 ::1/128
eth0@if27        UP             172.28.0.5/24
```

## 2. Découverte nmap de la plage du labo

`-sn` fait une découverte d'hôtes sans scanner leurs ports :

```bash
nmap -sn 172.28.0.0/24
```

Lors de la validation, nmap a signalé **7 hôtes actifs** :

| Adresse | Hôte/role |
|---|---|
| `172.28.0.1` | passerelle Docker |
| `172.28.0.5` | conteneur scanner |
| `172.28.0.10` | DNS du labo |
| `172.28.0.20` | `web` |
| `172.28.0.21` | `web2` |
| `172.28.0.30` | `cache` |
| `172.28.0.40` | `db` |

Les noms affichés par nmap peuvent varier selon Docker. Dans ce réseau local,
nmap peut s'appuyer sur ARP ; la sortie exacte de la méthode de découverte
dépend de l'environnement et des privilèges.

## 3. Vérifier ICMP et TCP manuellement

Les commandes ICMP du TP :

```bash
ping -c 2 web
ping -c 2 db
```

Résultats observés : 2 paquets transmis et reçus pour `web` comme pour `db`,
soit **0 % de perte** dans les deux cas.

Le conteneur inclut `netcat-openbsd`, qui fournit la commande `nc` (et non le
binaire `ncat`). Les commandes TCP ping équivalentes sont :

```bash
nc -z -v -w 2 web 80
nc -z -v -w 2 db 5432
```

Résultats observés :

```text
Connection to web (172.28.0.20) 80 port [tcp/http] succeeded!
Connection to db (172.28.0.40) 5432 port [tcp/postgresql] succeeded!
```

Une connexion acceptée indique un port ouvert. Un refus immédiat (`RST`) prouve
aussi qu'un hôte a répondu, même si le port est fermé. À l'inverse, silence ou
timeout signifie seulement qu'aucune réponse n'a été reçue : un filtrage peut
en être la cause.

## 4. Voir l'effet de `-Pn`

`-Pn` saute la phase de découverte, considère la cible comme active et lance le
scan de port demandé :

```bash
nmap -Pn -p 80 web
```

Résultat observé :

```text
PORT   STATE SERVICE
80/tcp open  http
```

`-Pn` peut être utile si l'hôte est connu et autorisé mais ignore les sondes de
découverte. Sur une grande plage, il augmente le nombre de cibles effectivement
scannées.

## 5. Lancer la découverte miniscan sur les services

Le module de démonstration résout `web` et `db`, puis filtre les cibles qui
répondent sur au moins un port témoin :

```bash
python -m miniscan.discovery.hosts
```

Résultat observé :

```text
['172.28.0.20', '172.28.0.40']
```

Les noms DNS sont développés en adresses IP avant découverte. `is_host_up`
essaie les ports témoins 80, 443 et 22 par défaut. Une réponse `OPEN` ou
`CLOSED` suffit pour considérer l'hôte comme répondant ; `FILTERED` sur tous
les ports donne `False`, qui signifie « pas de preuve de vie », et non « hôte
certainement éteint ».

Tester explicitement les quatre services requis par le TP :

```bash
python -c 'from miniscan.discovery.hosts import discover; print(discover(["web", "web2", "cache", "db"], timeout=0.25))'
```

Résultat observé :

```text
['web', 'web2', 'cache', 'db']
```

Vérifier une adresse libre du sous-réseau :

```bash
python -c 'from miniscan.discovery.hosts import is_host_up; print(is_host_up("172.28.0.250", ports=(80,), timeout=0.25))'
```

Résultat observé : `False`.

## 6. Utiliser le mode forcé

`force=True` est l'équivalent du **préfiltrage** `-Pn` : toutes les cibles
fournies sont conservées sans sonde de découverte.

```bash
python -c 'from miniscan.discovery.hosts import discover; print(discover(["web", "web2", "cache", "db"], force=True))'
```

Résultat observé :

```text
['web', 'web2', 'cache', 'db']
```

Ce mode ne rend pas un éventuel scan ultérieur passif : le scan de ports
émettra ses propres connexions.

## 7. Découvrir une petite plage avec la limite de sécurité

Développer et découvrir le `/28` du début du sous-réseau :

```bash
python -c 'from miniscan.discovery.hosts import discover; from net.targets import expand_targets; print(discover(expand_targets("172.28.0.0/28"), timeout=0.25))'
```

Résultat observé :

```text
['172.28.0.1', '172.28.0.5', '172.28.0.10']
```

Le `/28` couvre `.0` à `.15` : il ne comprend donc pas `web` (`.20`) ni les
autres services plus loin dans le réseau. Pour inclure `web`, `web2` et
`cache`, tout en restant sur une petite plage :

```bash
python -c 'from miniscan.discovery.hosts import discover; from net.targets import expand_targets; print(discover(expand_targets("172.28.0.0/27"), timeout=0.25))'
```

Résultat observé :

```text
['172.28.0.1', '172.28.0.5', '172.28.0.10', '172.28.0.20', '172.28.0.21', '172.28.0.30']
```

Le `/27` couvre `.0` à `.31` et reste sous la limite de 1 024 adresses
utilisables. `db` (`.40`) est hors de cette plage.

## 8. Relancer les tests et le lint

Les tests unitaires simulent les réponses TCP. Le test d'intégration envoie des
sondes aux seuls services et adresses du labo ; il est activé explicitement
avec la variable suivante :

```bash
MINISCAN_DISCOVERY_LIVE=1 python -m pytest -q tests/test_discovery.py
ruff check net/tcp.py miniscan/discovery/hosts.py tests/test_discovery.py
git diff --check
```

Résultats observés :

```text
12 passed
All checks passed!
```

Sans `MINISCAN_DISCOVERY_LIVE=1`, le test d'intégration est ignoré et les tests
unitaires n'émettent pas de trafic réseau.

## 9. Scanner les ports TCP — module 09

Comparer un scan nmap TCP connect sur quelques ports de `web` :

```bash
nmap -sT -p 22,80,443,8080 web
```

Résultat : le port `80/tcp` est ouvert ; les ports sans service dans cette
sélection sont fermés dans cette exécution :

```text
PORT     STATE  SERVICE
22/tcp   closed ssh
80/tcp   open   http
443/tcp  closed https
8080/tcp closed http-proxy
```

Lancer la fonction Python sur le même hôte et la même sélection :

```bash
python -m miniscan.scan.scanner
```

Résultat observé :

```text
web -> ports ouverts : [80]
```

Tester `scan_hosts` : la fonction passe d'abord par la découverte TCP et ne
scanne ensuite que les cibles retenues :

```bash
python -c 'from miniscan.scan.scanner import scan_hosts; print([(r.host, r.open_ports()) for r in scan_hosts(["web"], ports=(80, 443), timeout=0.25, randomize=False)])'
```

Résultat observé :

```text
[('web', [80])]
```

Mesurer un scan séquentiel de 1 000 ports du service web dans le labo :

```bash
time nmap -sT -p 1-1000 web
```

La validation a trouvé `80/tcp open` et 999 ports fermés ; le temps réel
mesuré était **0,636 s** (temps interne Nmap : 0,31 s). C'est une mesure de
cette exécution locale, et non une performance garantie.

Exécuter les tests simulés, puis le test d'intégration discovery autorisé :

```bash
python -m pytest -q tests/test_scanner.py tests/test_discovery.py
MINISCAN_DISCOVERY_LIVE=1 python -m pytest -q tests/test_discovery.py
ruff check miniscan/scan/scanner.py tests/test_scanner.py tests/test_discovery.py
```

Résultats observés : `26 passed, 1 skipped`, puis `12 passed` avec le test
d'intégration activé ; Ruff indique `All checks passed!`.

## 10. Comparer les modes concurrents — module 10

Les tests unitaires des trois modes et du rate limiter sont simulés :

```bash
python3 -m pytest -q tests/test_scanner.py tests/test_scan_perf.py tests/test_discovery.py
ruff check miniscan/scan/scanner.py miniscan/scan/perf.py miniscan/scan/benchmark.py tests/test_scanner.py tests/test_scan_perf.py
```

Lancer le benchmark sur les 1 000 ports du seul hôte web du labo :

```bash
python3 -m miniscan.scan.benchmark
```

Le tableau compare le temps, le nombre de ports ouverts et vérifie que les
cartes d'états des modes séquentiel, threadés et asyncio sont identiques. Par
défaut il compare les pools de 50, 200 et 1 000 workers, avec 100 sondes/s au
maximum. Résultat observé lors d'un passage avec le pool threadé à 50 workers :

| Mode | Durée observée | Ports ouverts |
|---|---:|---:|
| séquentiel | 10,13 s | 1 |
| threadé (50 workers) | 10,15 s | 1 |
| threadé (200 workers) | 10,16 s | 1 |
| threadé (1 000 workers) | 10,28 s | 1 |
| asyncio (100 tâches max.) | 11,67 s | 1 |

Cette mesure ponctuelle n'a pas montré d'accélération : le plafond commun de
débit limite le gain quand les ports répondent vite, et asyncio a ajouté un
peu de coût. Les durées ne sont pas généralisables.

Comparer les profils temporels nmap, toujours dans le labo :

```bash
time nmap -sT -T2 -p 1-1000 web
time nmap -sT -T4 -p 1-1000 web
```

`T2` privilégie un rythme prudent ; `T4` réduit les délais. Sur les ports qui
répondent immédiatement, le rate limiter peut rapprocher les durées miniscan.
La concurrence aide surtout à recouvrir des attentes longues ; elle ne doit
pas conduire à augmenter sans raison le débit vers la cible.

Mesures observées sur `web` : `-T2` a pris 400,73 s (temps réel 6 min 40,959 s)
et `-T4` 0,24 s (temps réel 0,337 s). Tous deux ont trouvé `80/tcp open` et
999 ports fermés.

## 11. Fin de démonstration

Sortir du conteneur, puis arrêter les services depuis WSL :

```bash
exit
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml down
```

## Limites à mentionner

- La découverte TCP n'est pas infaillible : des pare-feu peuvent filtrer tous
  les ports témoins d'un hôte actif.
- ICMP, TCP et UDP sont des types de sondes différents ; ARP est limité au
  segment local.
- `nmap -sn` et `miniscan.discovery` n'affichent pas nécessairement la même
  liste : les outils peuvent employer des sondes différentes.
- Un RST indique qu'une pile réseau a répondu et que le port est fermé ; il ne
  signifie pas qu'un service applicatif écoute sur ce port.
