# Module 15 — détection, rapport et orchestration CLI

## Réalisation

- Le moteur `miniscan.detect.engine` charge les templates YAML avec
  `safe_load`, n'autorise que des requêtes GET à chemins relatifs, plafonne la
  taille des réponses et rapporte uniquement les indices correspondants.
- Le rapport produit un JSON UTF-8 et un résumé lisible. Une notification
  Discord est disponible uniquement si le webhook est fourni explicitement
  dans `MINISCAN_DISCORD_WEBHOOK` ; seul le résumé est envoyé.
- `miniscan scan` orchestre découverte d'hôte, scan TCP borné, identification
  des services, et, avec `--web`, fingerprinting, inventaire de contenu et
  détection YAML.
- L'orchestration refuse les cibles hors labo. La reconnaissance passive
  externe est explicitement marquée comme ignorée dans le rapport local.

## Validation observée

La commande CLI du labo sur `web:80` a généré le JSON et le résumé attendus :
port 80 ouvert, nginx 1.27.5, fingerprint nginx ; l'inventaire a signalé
`/admin/` et `/backup/`. Le template `.git/HEAD` n'a pas correspondu au site
factice.

La suite complète donne `133 passed, 5 skipped`. Ruff et mypy passent sur les
fichiers du module 15 et leurs dépendances directes. Des diagnostics de Ruff
et mypy existent dans d'autres fichiers préexistants et hors de ce périmètre.

Voir le [guide des commandes](./RESUME-ORCHESTRATION-DETECTION-COMMANDES-2026-10-21.md).
