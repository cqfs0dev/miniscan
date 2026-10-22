# Dernière démo — retest des modules 14 et 15

**Date du retest : 22 octobre 2026**
**Environnement :** conteneur `scanner` du labo Docker isolé. Les sondes HTTP
et DNS ont été limitées aux hôtes du labo.

## Module 13 — inventaire de contenu web

### Inventaire simple

```bash
python -m miniscan.web.content
```

Résultat observé :

```text
{'path': '/admin', 'status': 301, 'size': 169, 'location': 'http://web/admin/'}
{'path': '/admin/', 'status': 200, 'size': 245}
{'path': '/backup', 'status': 301, 'size': 169, 'location': 'http://web/backup/'}
{'path': '/backup/', 'status': 403, 'size': 153}
{'path': '/index.html', 'status': 200, 'size': 220}
{'path': '/robots.txt', 'status': 200, 'size': 51}
{'path': '/secret', 'status': 301, 'size': 169, 'location': 'http://web/secret/'}
{'path': '/secret/', 'status': 403, 'size': 153}
```

### Récursion optionnelle limitée à un niveau

```bash
python - <<'PY'
from pathlib import Path
from miniscan.web.content import discover_content, load_wordlist

words = load_wordlist(str(Path("wordlists/common-mini.txt")))
hits = discover_content(
    "http://web/",
    words,
    extensions=("", ".bak", ".php"),
    rate=20,
    max_workers=5,
    recursive=True,
)
for hit in hits:
    print(hit)
print(f"Résultats récursifs: {len(hits)}")
PY
```

Résultat : 9 entrées, dont `/admin/index.html` découvert sous le répertoire
`/admin/`.

### Tests et vérification des pistes du site

```bash
python -m pytest -q tests/test_content.py
MINISCAN_CONTENT_LIVE=1 python -m pytest -q tests/test_content.py -k content_discovery_finds_lab_directories_and_filters_random_path
ruff check miniscan/web/content.py tests/test_content.py
mypy miniscan/web/content.py
curl -s http://web/robots.txt
```

Résultats : `21 passed, 1 skipped` ; test live `1 passed, 21 deselected` ;
Ruff et mypy passent. Le fichier `robots.txt` renvoie :

```text
User-agent: *
Disallow: /admin/
Disallow: /backup/
```

## Préparation

Le labo était déjà démarré ; les conteneurs `scanner`, `web`, `web2`, `dns`,
`cache` et `db` étaient actifs. Depuis la racine du dépôt, les commandes
documentées pour le lancer ou entrer dans le conteneur restent :

```bash
docker compose -f labo/docker-compose.yml up -d --build
docker compose -f labo/docker-compose.yml exec scanner bash
cd /work
```

## Module 14 — sous-domaines et virtual hosts

### Recherche dans la zone DNS du labo

```bash
python -m miniscan.web.subdomains
```

Résultat :

```text
[{'hostname': 'admin.labo.test', 'addresses': ['172.28.0.21'], 'source': 'wordlist'},
 {'hostname': 'api.labo.test', 'addresses': ['172.28.0.20'], 'source': 'wordlist'},
 {'hostname': 'dev.labo.test', 'addresses': ['172.28.0.21'], 'source': 'wordlist'},
 {'hostname': 'ns1.labo.test', 'addresses': ['172.28.0.10'], 'source': 'wordlist'},
 {'hostname': 'staging.labo.test', 'addresses': ['172.28.0.20'], 'source': 'wordlist'},
 {'hostname': 'vpn.labo.test', 'addresses': ['172.28.0.22'], 'source': 'wordlist'},
 {'hostname': 'www.labo.test', 'addresses': ['172.28.0.20'], 'source': 'wordlist'}]
```

L'appel direct avec le DNS autoritaire a donné les mêmes sept noms :

```bash
python - <<'PY'
from miniscan.web.subdomains import enumerate_subdomains, load_wordlist

words = load_wordlist("wordlists/subdomains-mini.txt")
print(enumerate_subdomains(
    "labo.test",
    words,
    nameservers=["172.28.0.10"],
    rate=5,
))
PY
```

### Comparaison des virtual hosts

```bash
python -m miniscan.web.vhosts
```

Sortie observée :

```text
[]
```

Le site web factice n'a renvoyé aucune différence détectable par rapport à la
réponse de référence du nom aléatoire ; aucun virtual host distinct n'a donc
été rapporté.

### Tests et qualité du module 14

```bash
python -m pytest -q tests/test_subdomains.py tests/test_vhosts.py
ruff check miniscan/lab_scope.py miniscan/web/subdomains.py miniscan/web/vhosts.py tests/test_subdomains.py tests/test_vhosts.py
mypy miniscan/lab_scope.py miniscan/web/subdomains.py miniscan/web/vhosts.py
```

Résultats observés : les tests ciblés font partie de la suite complète réussie
ci-dessous ; Ruff et mypy ciblés terminent sans erreur.

## Module 15 — détection et orchestration

### Scan orchestré et création du rapport

```bash
python -m miniscan.cli scan \
  --target web \
  --web \
  --ports 80 \
  --rate 20 \
  --timeout 0.5 \
  --report /tmp/miniscan-module15.json
```

Résumé affiché :

```text
Miniscan — cible : 172.28.0.20
- 172.28.0.20: ports ouverts 80
```

Le rapport JSON a été relu et validé. Il contient :

```text
Cible : web
Hôte résolu : 172.28.0.20
Port : 80 OPEN
Service : nginx 1.27.5
Chemins : /admin, /admin/, /backup, /backup/, /index.html, /robots.txt,
          /secret, /secret/
Détections par template : aucune
```

### Moteur de templates

```bash
python -m miniscan.detect.engine
```

Sortie :

```text
[]
```

Le site de test ne correspond pas au template fourni pour `/.git/HEAD`.

### Tests et qualité du module 15

```bash
python -m pytest -q tests/test_subdomains.py tests/test_vhosts.py tests/test_detect_engine.py tests/test_report.py tests/test_cli.py
ruff check miniscan/lab_scope.py miniscan/discovery miniscan/web/subdomains.py miniscan/web/vhosts.py miniscan/detect/engine.py miniscan/output/report.py miniscan/cli.py tests/test_subdomains.py tests/test_vhosts.py tests/test_detect_engine.py tests/test_report.py tests/test_cli.py
mypy miniscan/lab_scope.py miniscan/discovery miniscan/web/subdomains.py miniscan/web/vhosts.py miniscan/detect/engine.py miniscan/output/report.py miniscan/cli.py
```

Tests ciblés : `24 passed`. Ruff et mypy ciblés passent.

## Vérification complète

```bash
python -m pytest -q
```

```text
134 passed, 5 skipped
```

Vérifications supplémentaires exécutées depuis la racine du dépôt :

```bash
git diff --check
docker compose -f labo/docker-compose.yml ps --status running
```

`git diff --check` passe ; les six conteneurs du labo sont restés actifs.
Les fonctions passives externes et la notification Discord n'ont pas été
activées pendant cette démonstration.
