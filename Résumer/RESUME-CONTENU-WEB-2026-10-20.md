# Module 13 — inventaire de contenu web

## Objectif

Repérer des chemins et fichiers probables sur un service web autorisé, avec une
wordlist locale, sans télécharger ni exploiter les contenus trouvés.

## Réalisation

La brique `miniscan.web.content` charge une wordlist en supprimant commentaires,
lignes vides et doublons, puis vérifie les chemins sans extension et les
extensions demandées. Elle calibre les réponses soft-404 avec un chemin
aléatoire, ne suit pas les redirections et rapporte le chemin, le code HTTP, la
taille et, si présent, l'en-tête `Location`.

Les requêtes partagent le `RateLimiter` du module 10 (20 requêtes/s par défaut)
et utilisent un pool de taille bornée. La récursion est désactivée par défaut ;
si elle est activée, elle ne descend que d'un niveau et sonde au plus dix
répertoires. Le volume maximal potentiel est plafonné à 5 000 requêtes.
L'utilisation est limitée aux noms de labo, à `localhost`, aux noms `.test` et
au sous-réseau Docker du labo.

## Validation dans le labo

La wordlist `wordlists/common-mini.txt` a trouvé notamment `/admin/` (200) et
`/backup/` (403), ainsi que `/index.html` et `/robots.txt` (200). Les chemins
`/backup` et `/secret` redirigent vers leurs versions avec barre oblique
(301) ; les versions finales `/backup/` et `/secret/` répondent 403. Le chemin
aléatoire de calibration n'apparaît pas parmi les résultats.

Avec la récursion activée et les extensions vides, `.bak` et `.php`, l'essai
effectué dans le labo a produit 9 résultats et 909 requêtes HTTP. La valeur
inclut la calibration et le parcours des candidats aux niveaux autorisés.

Tests : `21 passed, 1 skipped` pour la suite unitaire ; test d'intégration
opt-in du labo : `1 passed`. Ruff et mypy passent.

## Limites

Un code 403 indique que le serveur refuse l'accès, pas que la ressource est
exploitable. Une calibration soft-404 basée sur le couple code/taille peut
laisser passer ou filtrer certains contenus si le serveur varie ses pages
d'erreur. Les résultats dépendent de la wordlist, des extensions et de la
configuration du serveur ; ils ne constituent pas une preuve d'absence.

Voir le [guide des commandes](./RESUME-CONTENU-WEB-COMMANDES-2026-10-20.md).
