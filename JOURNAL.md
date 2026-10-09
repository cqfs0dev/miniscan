# Journal de bord — reconnaissance et scan passif

Ce journal rassemble les séances documentées et sert de porte d'entrée vers les
comptes rendus. Il distingue les activités réellement consignées des travaux à
compléter : seules les dates indiquées ci-dessous sont attestées par les
comptes rendus disponibles.

## Vue d'ensemble

| Date documentée | Étape | Travail principal | Compte rendu |
|---|---|---|---|
| 5 octobre 2026 | DNS — module 05 | Résolution de types DNS, expansion de `web`, PTR et tests simulés | [Exercices DNS](./EXERCICE-DNS.md) |
| 6 octobre 2026 | HTTP/TLS — module 06 | Client socket brut, client structuré, statuts HTTP et certificat TLS | [Résumé HTTP](./RESUME-HTTP-2026-10-06.md) |
| 9 octobre 2026 | Reconnaissance passive — module 07 | WHOIS, Certificate Transparency, DNS croisé, Shodan et tests mockés | [Résumé de reconnaissance passive](./RESUME-RECON-PASSIVE-2026-10-09.md) |

## Progression pédagogique sur deux semaines

### Semaine 1 — comprendre et observer les protocoles

#### 5 octobre — DNS

- **Objectif :** lire les enregistrements DNS courants et convertir un nom en
  adresse IP utilisable dans le labo.
- **Travail consigné :** résolution A/AAAA/CNAME/NS/MX/TXT, résolution PTR,
  expansion de `web`, analyse d'exemples publics.
- **Validation consignée :** tests simulés pour les réponses DNS et la
  résolution de cible. Le compte rendu décrit le comportement observé et les
  commandes permettant de le reproduire.
- **À retenir :** un CNAME est un alias ; une réponse absente n'est pas la même
  chose qu'un nom inexistant ; un PTR associe une IP à un nom si cet
  enregistrement existe.
- **Détail :** [EXERCICE-DNS.md](./EXERCICE-DNS.md).

#### 6 octobre — HTTP et TLS

- **Objectif :** décomposer une requête/réponse HTTP et comprendre les indices
  fournis par les en-têtes, les statuts et les certificats.
- **Travail consigné :** requête HEAD via socket, sonde structurée avec
  `requests`, extraction de SAN avec SNI, vérification de `/`, `/admin/` et
  d'un chemin absent dans le labo.
- **Résultats labo :** `/` et `/admin/` renvoient 200 ; `/inexistant` renvoie
  404 ; `OPTIONS /` renvoie 405 ; `Server` et `X-Powered-By` donnent des
  indications sur la configuration du serveur.
- **À retenir :** les redirections restent visibles avec
  `allow_redirects=False` ; `Host` sélectionne un virtual host HTTP ; le
  certificat TLS est vérifié et son SNI doit correspondre au nom demandé.
- **Détail :** [RESUME-HTTP-2026-10-06.md](./RESUME-HTTP-2026-10-06.md) et
  [commandes HTTP](./RESUME-HTTP-COMMANDES-2026-10-06.md).

### Semaine 2 — collecter des indices publiquement disponibles

#### 9 octobre — reconnaissance passive

- **Objectif :** agréger des informations publiques sans sonder directement
  les hôtes visés.
- **Travail consigné :** WHOIS domaine/IP, consultation des journaux CT via
  crt.sh, résolution DNS des noms, lecture d'une fiche publique Shodan,
  implémentation d'un collecteur et tests mockés.
- **Résultats :** le WHOIS de `1.1.1.1` indiquait `APNIC-LABS` et `AS13335` ;
  Shodan affichait les résultats déjà indexés par le service tiers. crt.sh
  répondait HTTP 502 pendant l'essai : aucune liste CT live n'a donc été
  confirmée.
- **À retenir :** les données passives peuvent être obsolètes ou partielles ;
  un échec de collecte n'est pas la preuve qu'il n'existe aucun sous-domaine ;
  trouver une ressource n'autorise pas à la sonder.
- **Détail :** [résumé passif](./RESUME-RECON-PASSIVE-2026-10-09.md) et
  [commandes passives](./RESUME-RECON-COMMANDES-2026-10-09.md).

## Synthèse

La progression va des noms et enregistrements DNS vers l'observation HTTP/TLS,
puis vers la collecte passive de données déjà publiées par des tiers. Elle
sépare l'observation de sources publiques des requêtes actives adressées à une
cible. Les tests DNS, HTTP et reconnaissance passive s'appuient sur des réponses
simulées afin de rester reproductibles sans dépendre d'Internet.

Les documents disponibles consignent trois séances datées, et non chaque jour
des deux semaines. Ajouter une entrée datée seulement lorsqu'une séance et son
travail peuvent être confirmés.
