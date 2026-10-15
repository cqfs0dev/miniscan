# miniscan

Scanner de reconnaissance réseau et web **éducatif**, construit « from scratch »
en Python et Bash dans le cadre d'un stage CIEL. **Reconnaissance et
énumération uniquement ; aucune exploitation.**

> Usage sur des cibles **autorisées uniquement**. Voir [DISCLAIMER.md](DISCLAIMER.md)
> et le module 00 du cours. Consigner les autorisations dans
> [AUTORISATIONS.md](AUTORISATIONS.md).

## Démarrage rapide — labo isolé

```bash
docker compose -f labo/docker-compose.yml up -d --build
docker compose -f labo/docker-compose.yml exec scanner bash
cd /work
pip install -e ".[dev]"
```

## Structure

- `miniscan/` : briques Python du scanner, organisées par domaine.
- `net/` : utilitaires réseau et expansion des cibles.
- `labo/` : environnement Docker de test isolé.
- `wordlists/` : petits sous-ensembles pour l'énumération.
- `tests/` : tests unitaires et d'intégration.

## Carnet et comptes rendus

- [Bilan des deux premières semaines](./BILAN-DEUX-SEMAINES.md) : synthèse et
  progression des séances actuellement documentées.
- [Journal de bord](./JOURNAL.md) : chronologie vérifiée des séances.
- [Exercices DNS](./EXERCICE-DNS.md).
- [Résumé HTTP du 6 octobre](./RESUME-HTTP-2026-10-06.md) et
  [guide des commandes HTTP](./RESUME-HTTP-COMMANDES-2026-10-06.md).
- [Résumé de reconnaissance passive du 9 octobre](./RESUME-RECON-PASSIVE-2026-10-09.md)
  et [guide des commandes passives](./RESUME-RECON-COMMANDES-2026-10-09.md).
- [Résumé de découverte d'hôtes du 12 octobre](./RESUME-DISCOVERY-2026-10-12.md)
  et [guide des commandes du TP](./RESUME-DISCOVERY-COMMANDES-2026-10-12.md).
- [Bilan des modules 09 et 10](./BILAN-MODULES-09-10.md) : commandes,
  résultats de scans et tests.
- [Résumé du scan de ports du 13 octobre](./RESUME-SCAN-2026-10-13.md) et
  [guide des commandes](./RESUME-SCAN-COMMANDES-2026-10-13.md).
- [Résumé concurrence et performance du 14 octobre](./RESUME-SCAN-CONCURRENCE-2026-10-14.md)
  et [guide des commandes](./RESUME-SCAN-CONCURRENCE-COMMANDES-2026-10-14.md).
- [Démonstration miniscan — découverte d'hôtes](./DEMO%20mini%20scan.md) :
  scénario complet, commandes et résultats constatés, complété par les scans
  séquentiel et concurrents.

## Utilisation et statut

Le projet est un support pédagogique en cours de réalisation. Les comptes
rendus indiquent précisément les séances validées et les éventuelles limites
des essais réseau ; les services externes peuvent être indisponibles.
