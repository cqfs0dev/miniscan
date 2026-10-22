# Module 13 — commandes d'inventaire de contenu web

Toutes les sondes actives ci-dessous visent `web`, service du labo Docker isolé.
Depuis la racine du dépôt :

```bash
docker compose -f labo/docker-compose.yml up -d --build
docker compose -f labo/docker-compose.yml exec scanner bash
cd /work
pip install -e ".[dev]"
```

## Lancer l'inventaire simple

Le module utilise la wordlist du projet et les extensions configurées dans son
exemple `__main__` (``, `.bak` et `.php`). Le débit est de 20 requêtes/s, sans
récursion :

```bash
python -m miniscan.web.content
```

Pour activer la récursion optionnelle sur un seul niveau :

```bash
python - <<'PY'
from pathlib import Path
from miniscan.web.content import discover_content, load_wordlist

words = load_wordlist(str(Path("wordlists/common-mini.txt")))
for hit in discover_content(
    "http://web/",
    words,
    extensions=("", ".bak", ".php"),
    rate=20,
    max_workers=5,
    recursive=True,
):
    print(hit)
PY
```

La cible est volontairement restreinte aux hôtes du labo. Ne remplacez pas
`web` par un domaine public ou une cible non autorisée.

## Rejouer les validations

```bash
python -m pytest -q tests/test_content.py
ruff check miniscan/web/content.py tests/test_content.py
mypy miniscan/web/content.py
```

Le test réseau est désactivé par défaut ; son activation est limitée au service
`web` du labo :

```bash
MINISCAN_CONTENT_LIVE=1 python -m pytest -q tests/test_content.py -k content_discovery_finds_lab_directories_and_filters_random_path
```

Résultats obtenus : suite unitaire `21 passed, 1 skipped`, test live `1 passed`,
Ruff sans problème et mypy sans erreur.

Pour vérifier les pistes documentées par le site :

```bash
curl -s http://web/robots.txt
```

Il signale `/admin/` et `/backup/`. Un statut 403 est consigné comme indice de
chemin existant, sans tenter de contourner le refus.
