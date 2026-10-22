# Module 15 — commandes de scan orchestré et rapport

Toutes les commandes actives sont limitées au service local `web`.

## Scanner et produire un rapport JSON

Depuis `/work` dans le conteneur du labo :

```bash
python -m miniscan.cli scan \
  --target web \
  --web \
  --ports 80 \
  --rate 20 \
  --timeout 0.5 \
  --report /tmp/miniscan-module15.json
```

La commande affiche un résumé lisible et écrit les détails JSON au chemin
indiqué. `--web` active fingerprinting, inventaire de contenu et templates de
détection.

## Moteur de templates

```bash
python -m miniscan.detect.engine
```

Le template fourni constate uniquement une éventuelle réponse contenant
`ref:` sur `/.git/HEAD`; il ne télécharge pas d'autres fichiers et ne tente
aucune exploitation.

## Tests et contrôles

```bash
python -m pytest -q
ruff check miniscan/lab_scope.py miniscan/discovery miniscan/web/subdomains.py miniscan/web/vhosts.py miniscan/detect/engine.py miniscan/output/report.py miniscan/cli.py tests/test_subdomains.py tests/test_vhosts.py tests/test_detect_engine.py tests/test_report.py tests/test_cli.py
mypy miniscan/lab_scope.py miniscan/discovery miniscan/web/subdomains.py miniscan/web/vhosts.py miniscan/detect/engine.py miniscan/output/report.py miniscan/cli.py
```

La notification Discord est désactivée par défaut. Pour l'utiliser, configurer
explicitement `MINISCAN_DISCORD_WEBHOOK` dans l'environnement du conteneur ; le
secret du webhook n'est jamais inclus dans le rapport ou le résumé affiché.
