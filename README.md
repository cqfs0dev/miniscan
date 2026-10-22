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

- [Bilans et résumés](./R%C3%A9sumer/) : comptes rendus des modules et
  commandes détaillées.
- [Bilan des deux premières semaines](./R%C3%A9sumer/BILAN-DEUX-SEMAINES.md) : synthèse et
  progression des séances actuellement documentées.
- [Journal de bord](./JOURNAL.md) : chronologie vérifiée des séances.
- [Exercices DNS](./EXERCICE-DNS.md).
- [Résumé HTTP du 6 octobre](./R%C3%A9sumer/RESUME-HTTP-2026-10-06.md) et
  [guide des commandes HTTP](./R%C3%A9sumer/RESUME-HTTP-COMMANDES-2026-10-06.md).
- [Résumé de reconnaissance passive du 9 octobre](./R%C3%A9sumer/RESUME-RECON-PASSIVE-2026-10-09.md)
  et [guide des commandes passives](./R%C3%A9sumer/RESUME-RECON-COMMANDES-2026-10-09.md).
- [Résumé de découverte d'hôtes du 12 octobre](./R%C3%A9sumer/RESUME-DISCOVERY-2026-10-12.md)
  et [guide des commandes du TP](./R%C3%A9sumer/RESUME-DISCOVERY-COMMANDES-2026-10-12.md).
- [Bilan des modules 09 et 10](./R%C3%A9sumer/BILAN-MODULES-09-10.md) : commandes,
  résultats de scans et tests.
- [Résumé du scan de ports du 13 octobre](./R%C3%A9sumer/RESUME-SCAN-2026-10-13.md) et
  [guide des commandes](./R%C3%A9sumer/RESUME-SCAN-COMMANDES-2026-10-13.md).
- [Résumé concurrence et performance du 14 octobre](./R%C3%A9sumer/RESUME-SCAN-CONCURRENCE-2026-10-14.md)
  et [guide des commandes](./R%C3%A9sumer/RESUME-SCAN-CONCURRENCE-COMMANDES-2026-10-14.md).
- [Résumé détection de services du 16 octobre](./R%C3%A9sumer/RESUME-SERVICES-2026-10-16.md)
  et [guide des commandes](./R%C3%A9sumer/RESUME-SERVICES-COMMANDES-2026-10-16.md).
- [Résumé fingerprinting web du 19 octobre](./R%C3%A9sumer/RESUME-WEB-FINGERPRINT-2026-10-19.md)
  et [guide des commandes](./R%C3%A9sumer/RESUME-WEB-FINGERPRINT-COMMANDES-2026-10-19.md).
- [Résumé de l'inventaire de contenu web du 20 octobre](./R%C3%A9sumer/RESUME-CONTENU-WEB-2026-10-20.md)
  et [guide des commandes](./R%C3%A9sumer/RESUME-CONTENU-WEB-COMMANDES-2026-10-20.md).
- [Résumé du module 14 — sous-domaines et virtual hosts](./R%C3%A9sumer/RESUME-SOUS-DOMAINES-VHOSTS-2026-10-21.md)
  et [guide des commandes](./R%C3%A9sumer/RESUME-SOUS-DOMAINES-VHOSTS-COMMANDES-2026-10-21.md).
- [Résumé du module 15 — détection et orchestration](./R%C3%A9sumer/RESUME-ORCHESTRATION-DETECTION-2026-10-21.md)
  et [guide des commandes](./R%C3%A9sumer/RESUME-ORCHESTRATION-DETECTION-COMMANDES-2026-10-21.md).
- [Démonstration miniscan — découverte d'hôtes](./DEMO%20mini%20scan.md) :
  scénario complet, commandes et résultats constatés, complété par les scans
  séquentiel et concurrents, ainsi que les modules web 13 à 15.

## Utilisation et statut

Le projet est un support pédagogique en cours de réalisation. Les comptes
rendus indiquent précisément les séances validées et les éventuelles limites
des essais réseau ; les services externes peuvent être indisponibles.
