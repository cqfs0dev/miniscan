# Guide des commandes — module 09, scan TCP

Toutes les commandes de scan ci-dessous sont actives. Les lancer dans le
conteneur scanner du labo isolé, et ne jamais les transposer à un réseau tiers
sans autorisation.

## 1. Démarrer le labo

Depuis WSL, à la racine du dépôt :

```bash
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml up -d --build
docker compose -f labo/docker-compose.yml ps
docker compose -f labo/docker-compose.yml exec scanner bash
cd /work
```

Vérifier l'adresse du scanner :

```bash
ip -brief addr
```

L'interface du conteneur scanner doit se trouver sur le réseau privé Docker
`172.28.0.0/24`.

## 2. Comparer le scan TCP connect avec nmap

Scanner quelques ports de `web` :

```bash
nmap -sT -p 22,80,443,8080 web
```

- `-sT` demande un scan TCP connect.
- `-p` restreint explicitement les ports sondés.
- L'état `open` signale une connexion établie, `closed` un refus et `filtered`
  l'absence de réponse concluante.

Scanner les ports 1 à 1000 sur le seul service web du labo et mesurer la durée :

```bash
time nmap -sT -p 1-1000 web
```

La durée dépend de l'image, du réseau et des timeouts effectifs. Consigner ici
la valeur réellement affichée par `time` ; ne pas la présenter comme une
mesure universelle. Nmap peut randomiser l'ordre des ports par défaut.

## 3. Utiliser le scanner Python sur quelques ports

Depuis `/work` :

```bash
python -c 'from miniscan.scan.scanner import scan_host; r = scan_host("web", ports="22,80,443,8080", timeout=0.25); print(r.host, r.ports, r.open_ports())'
```

La sortie liste les états rencontrés et les ports ouverts triés. Le port HTTP
80 de `web` est le service du labo déjà vérifié dans les exercices précédents ;
les autres états sont à lire dans la sortie effectivement observée.

Désactiver le mélange des ports pour faciliter la comparaison :

```bash
python -c 'from miniscan.scan.scanner import scan_host; r = scan_host("web", ports="22,80,443,8080", timeout=0.25, randomize=False); print(r.ports)'
```

## 4. Découverte préalable puis scan des seuls hôtes répondants

Le code Python suivant lance la découverte TCP, puis le scan de ports sur les
hôtes conservés :

```bash
python -c 'from miniscan.scan.scanner import scan_hosts; results = scan_hosts(["web", "web2", "cache", "db"], ports="80,443,8080", timeout=0.25, randomize=False); print([(r.host, r.open_ports()) for r in results])'
```

Mode forcé, analogue à ignorer le préfiltrage de découverte (`-Pn`) pour les
cibles connues et autorisées :

```bash
python -c 'from miniscan.scan.scanner import scan_hosts; results = scan_hosts(["web"], ports="80", timeout=0.25, randomize=False, force=True); print([(r.host, r.ports) for r in results])'
```

`force=True` n'est pas une protection contre le trafic : le scan de ports est
toujours envoyé.

## 5. Valider sans trafic réseau

Les tests de `test_scanner.py` utilisent des réponses simulées et ne nécessitent
pas que le labo soit démarré :

```bash
python -m pytest -q tests/test_scanner.py tests/test_discovery.py
ruff check miniscan/scan/scanner.py tests/test_scanner.py tests/test_discovery.py
git diff --check
```

Pour vérifier aussi la découverte réelle dans le réseau Docker isolé :

```bash
MINISCAN_DISCOVERY_LIVE=1 python -m pytest -q tests/test_discovery.py
```

Cette variable active uniquement le test discovery existant. Ne l'utiliser
qu'à l'intérieur du labo prévu.

## 6. Arrêter le labo

Quitter le conteneur puis, depuis WSL :

```bash
exit
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml down
```
