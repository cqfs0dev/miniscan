# miniscan

Scanner de reconnaissance reseau et web **educatif**, construit "from scratch" en Python
et Bash dans le cadre d'un stage CIEL. **Reconnaissance et enumeration uniquement, aucune
exploitation.**

> Usage sur cibles **autorisees uniquement**. Voir [DISCLAIMER.md](DISCLAIMER.md) et le
> module 00 du cours. Consigne tes autorisations dans [AUTORISATIONS.md](AUTORISATIONS.md).

## Demarrage rapide (labo isole)

    docker compose -f labo/docker-compose.yml up -d --build
    docker compose -f labo/docker-compose.yml exec scanner bash
    # une fois miniscan implemente :
    pip install -e ".[dev]"
    miniscan scan --target web --web --report rapport.json

## Structure

- `miniscan/`  : le paquet a construire, brique par brique (modules 00 a 15 du cours).
- `labo/`      : l'environnement Docker de test.
- `wordlists/` : petits sous-ensembles pour l'enumeration.
- `tests/`     : tests unitaires et d'integration (module 17).

## Statut

Squelette genere par l'appendice du cours. A implementer module par module ; chaque
fichier stub indique le module a suivre.
