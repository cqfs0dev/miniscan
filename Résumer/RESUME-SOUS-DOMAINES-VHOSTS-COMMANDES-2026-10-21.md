# Module 14 — commandes de découverte DNS et vhosts

Lancer les services du labo depuis la racine du projet, puis ouvrir le
conteneur scanner :

```bash
docker compose -f labo/docker-compose.yml up -d --build
docker compose -f labo/docker-compose.yml exec scanner bash
cd /work
```

## Sous-domaines

L'outil interroge exclusivement la zone privée du labo et son DNS autoritaire :

```bash
python -m miniscan.web.subdomains
```

Pour réutiliser les fonctions :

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

`include_passive=True` active la consultation crt.sh, mais uniquement sur
demande ; aucune requête directe n'est envoyée aux noms trouvés.

## Virtual hosts

```bash
python -m miniscan.web.vhosts
```

La commande compare le service `web` à un nom aléatoire, puis envoie les noms de
la wordlist comme en-tête `Host`. Le service factice du labo ne distingue pas
ces noms : une liste vide est le résultat attendu.

## Tests et contrôles

```bash
python -m pytest -q tests/test_subdomains.py tests/test_vhosts.py
ruff check miniscan/lab_scope.py miniscan/web/subdomains.py miniscan/web/vhosts.py tests/test_subdomains.py tests/test_vhosts.py
mypy miniscan/lab_scope.py miniscan/web/subdomains.py miniscan/web/vhosts.py
```
