# Guide des commandes — concurrence et performance

Les commandes de scan ici sont actives. Les exécuter uniquement dans le réseau
Docker isolé du projet, contre ses services autorisés. Elles ne visent aucun
service Internet public.

## 1. Démarrer le labo

Depuis WSL, à la racine du dépôt :

```bash
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml up -d --build
docker compose -f labo/docker-compose.yml ps
docker compose -f labo/docker-compose.yml exec scanner bash
cd /work
pip install -e ".[dev]"
```

## 2. Tester les trois modes miniscan

Exécuter les tests simulés (aucun paquet n'est émis par ces tests) :

```bash
python3 -m pytest -q tests/test_scanner.py tests/test_scan_perf.py tests/test_discovery.py
ruff check miniscan/scan/scanner.py miniscan/scan/perf.py miniscan/scan/benchmark.py tests/test_scanner.py tests/test_scan_perf.py
git diff --check
```

Le mode séquentiel utilise le rate limiter et un réessai `FILTERED` par défaut :

```bash
python3 -c 'from miniscan.scan.scanner import scan_host; r = scan_host("web", ports="22,80,443,8080", mode="sequential", randomize=False); print(r.ports)'
```

Comparer les modes threadé et asyncio sur les mêmes ports :

```bash
python3 -c 'from miniscan.scan.scanner import scan_host; print([(m, scan_host("web", ports="22,80,443,8080", mode=m, randomize=False).ports) for m in ("sequential", "threaded", "async")])'
```

Pour paramétrer explicitement le pool, la sémaphore, le débit ou les réessais :

```bash
python3 -c 'from miniscan.scan.scanner import scan_host; r = scan_host("web", ports="22,80,443,8080", mode="threaded", max_workers=50, rate=100, retries=1, randomize=False); print(r.open_ports())'
python3 -c 'from miniscan.scan.scanner import scan_host; r = scan_host("web", ports="22,80,443,8080", mode="async", concurrency=100, rate=100, retries=1, randomize=False); print(r.open_ports())'
```

## 3. Benchmarker les 1 000 ports du labo

Le script chronomètre successivement les modes séquentiel, threadé et asyncio,
compare la carte entière des états et imprime le nombre de ports ouverts.
Le débit par défaut est 100 sondes/s, commun aux trois modes :

```bash
python3 -m miniscan.scan.benchmark
```

Par défaut, l'outil compare le mode séquentiel, les pools threadés de 50, 200
et 1 000 workers, puis asyncio avec 100 tâches concurrentes. La cadence reste
plafonnée à 100 sondes/s. Pour comparer une seule taille de pool :

```bash
python3 -m miniscan.scan.benchmark --workers 50
python3 -m miniscan.scan.benchmark --workers 200
python3 -m miniscan.scan.benchmark --workers 1000
```

Pour une expérience courte, réduire explicitement la plage, toujours sur le
service labo :

```bash
python3 -m miniscan.scan.benchmark --host web --ports 1-100 --workers 50,200,1000 --rate 100
```

La limite de débit peut rendre les durées proches sur des ports fermés qui
répondent immédiatement. La concurrence est surtout visible quand les sondes
attendent des réponses ou des timeouts ; noter aussi les résultats pour
vérifier que le gain de temps ne réduit pas la fiabilité.

## 4. Comparer les gabarits de temps nmap

Ces scans sont uniquement à lancer sur `web` du labo :

```bash
time nmap -sT -T2 -p 1-1000 web
time nmap -sT -T4 -p 1-1000 web
```

`-T2` privilégie un rythme plus prudent ; `-T4` est plus rapide. Relever le
temps réellement affiché par `time`, le nombre d'états ouverts/fermés/filtrés
et la date. Les gabarits sont des profils, pas une mesure de sécurité ni une
autorisation de scanner une autre cible.

Résultats mesurés ici : `-T2` a pris 400,73 s de scan Nmap (temps réel
6 min 40,959 s) ; `-T4` a pris 0,24 s de scan Nmap (temps réel 0,337 s).
Les deux essais ont trouvé `80/tcp open`, avec 999 autres ports fermés.

## 5. Arrêter le labo

Quitter le conteneur scanner, puis depuis WSL :

```bash
exit
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml down
```
