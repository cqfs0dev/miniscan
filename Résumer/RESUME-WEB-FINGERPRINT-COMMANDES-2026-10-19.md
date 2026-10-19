# Commandes — Fingerprinting web (module 12)

Les commandes actives ci-dessous sont prévues uniquement pour le réseau Docker
privé du labo.

## Démarrer le labo

Depuis la racine du dépôt :

```bash
docker compose -f labo/docker-compose.yml up -d --build
docker compose -f labo/docker-compose.yml exec scanner bash
cd /work
```

## Observer les signaux HTTP

```bash
curl -sI http://web/
curl -sI http://web2/
curl -s http://web/ | grep -iE '<meta name="generator"|wp-content|_next|sites/default' || echo "aucun marqueur évident"
curl -sI http://web/ | grep -i '^set-cookie:' || echo "pas de cookie ici"
```

`web` doit annoncer nginx et `X-Powered-By: Labo-CMS/1.3`. Cet en-tête ne
permet pas de conclure à PHP. `web2` annonce Apache ; selon la configuration,
le HTML peut ne contenir aucun marqueur CMS.

## Lancer le fingerprinting

```bash
python -m miniscan.web.fingerprint
python -c 'from miniscan.web.fingerprint import fingerprint; print(fingerprint("http://web/"))'
python -c 'from miniscan.web.fingerprint import fingerprint; print(fingerprint("http://web2/"))'
python -c 'from miniscan.scan.scanner import scan_host; result = scan_host("web", ports=(80,), randomize=False, retries=0, fingerprint_web=True); print(result.web_fingerprints)'
```

Les résultats attendus dans le labo contiennent `nginx` pour `web` et
`Apache httpd` pour `web2`. Le résultat enrichi conserve aussi les champs
`generator`, `favicon` et `cdn`, qui peuvent valoir `None` en l'absence de
signal correspondant.

## Tests et qualité

Dans le conteneur scanner, installer les dépendances de développement si
nécessaire :

```bash
pip install -e ".[dev]"
python -m pytest -q tests/test_fingerprint.py tests/test_scanner.py
ruff check miniscan/web/fingerprint.py miniscan/scan/scanner.py tests/test_fingerprint.py tests/test_scanner.py
mypy miniscan/web/fingerprint.py miniscan/scan/scanner.py
```

Résultats observés : `25 passed, 1 skipped` pour les tests unitaires ciblés,
`1 passed` pour le test live du labo, et `81 passed, 3 skipped` pour la suite
disponible hors `tests/test_http.py`. Le test HTTP historique ne se collecte
pas car il importe `miniscan.http`, qui n'existe pas dans le dépôt actuel.
Ruff et mypy passent sur les fichiers modifiés.

`favicon_signatures.json` fournit uniquement trois empreintes de fixtures
locales afin de tester l'association hash/étiquette. Les noms comportent
`(test fixture)` à dessein : ce ne sont pas les vrais favicons des CMS.

Pour arrêter le labo après les essais, depuis WSL à la racine du dépôt :

```bash
docker compose -f labo/docker-compose.yml down
```
