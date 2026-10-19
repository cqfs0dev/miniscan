# Guide des commandes — identification de services

Les sondes décrites ci-dessous sont actives, mais en lecture seule. Les exécuter
uniquement depuis le conteneur scanner contre les services du labo fourni ou
un périmètre explicitement autorisé.

## 1. Démarrer le labo

Depuis WSL :

```bash
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml up -d --build
docker compose -f labo/docker-compose.yml exec scanner bash
cd /work
pip install -e ".[dev]"
```

## 2. Lire les bannières HTTP

```bash
curl -sI http://web/ | grep -i '^server:'
curl -sI http://web2/ | grep -i '^server:'
```

Comparer les valeurs `Server` du nginx et de l'Apache du labo. Elles dépendent
de la version d'image installée.

## 3. Interroger Redis en lecture

`PING` teste la réponse ; `INFO server` donne les informations du serveur et la
version. Ce sont des commandes de lecture :

```bash
printf 'PING\r\n' | nc -w2 cache 6379
printf 'INFO server\r\n' | nc -w2 cache 6379 | grep -i redis_version
```

Réponse attendue pour PING : `+PONG`. La version exacte doit être relevée dans
la sortie de la commande INFO ; elle peut varier selon l'image Redis utilisée.
L'image du scanner fournit `nc` (netcat-openbsd), mais pas la commande `ncat`.

Résultat observé dans cette exécution : `+PONG` avec PING et
`redis_version:7.4.11` dans INFO.

## 4. Comparer avec nmap

```bash
nmap -sV -p 80 web
nmap -sV -p 80 web2
nmap -sV -p 6379 cache
nmap -sV -p 5432 db
```

Ces scans sont limités aux services du labo. Nmap possède une base de sondes
beaucoup plus importante que les signatures pédagogiques de miniscan.

Résultats observés : `web` est détecté comme `nginx 1.27.5`, `web2` comme
`Apache httpd 2.4.68`, `cache:6379` comme `Redis 7.4.11`, et `db:5432` comme
`PostgreSQL 9.6.0 or later`.

## 5. Lancer l'identifieur miniscan

La commande identifie les services prévus dans le réseau Docker :

```bash
python3 -m miniscan.services.detect
```

Pour afficher un scan de ports enrichi par l'identification (requêtes
supplémentaires seulement sur les ports ouverts) :

```bash
python3 -m miniscan.scan.scanner
```

Depuis Python, l'intégration peut être activée explicitement :

```bash
python3 -c 'from miniscan.scan.scanner import scan_host; r = scan_host("web", ports="22,80,443", randomize=False, identify_open_ports=True); print(r.ports); print(r.services)'
```

Sortie observée de `python3 -m miniscan.scan.scanner` :

```text
web:22 closed
web:80 open (nginx 1.27.5)
web:81 closed
web:443 closed
web:8080 closed
```

## 6. Tests

Tests unitaires simulés, sans accès réseau :

```bash
python3 -m pytest -q tests/test_services.py tests/test_scanner.py
ruff check miniscan/services/detect.py miniscan/scan/scanner.py tests/test_services.py tests/test_scanner.py
```

Test d'intégration live opt-in, exclusivement sur les hôtes du labo :

```bash
MINISCAN_SERVICES_LIVE=1 python3 -m pytest -q tests/test_services.py
```

Résultats de cette validation : tests unitaires `28 passed, 1 skipped`;
intégration live `14 passed`; Ruff `All checks passed!`.

Pour vérifier le diff, sortir du conteneur et exécuter depuis la racine du
dépôt dans WSL (le répertoire `.git` n'est pas monté dans `/work`) :

```bash
git diff --check
```

## 7. Arrêter le labo

Quitter le conteneur, puis dans WSL :

```bash
exit
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml down
```
