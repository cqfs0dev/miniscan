# Journal de bord — reconnaissance et scan passif

Ce journal rassemble les séances documentées et sert de porte d'entrée vers les
comptes rendus. Il distingue les activités réellement consignées des travaux à
compléter : seules les dates indiquées ci-dessous sont attestées par les
comptes rendus disponibles.

## Vue d'ensemble

| Date documentée | Étape | Travail principal | Compte rendu |
|---|---|---|---|
| 5 octobre 2026 | DNS — module 05 | Résolution de types DNS, expansion de `web`, PTR et tests simulés | [Exercices DNS](./EXERCICE-DNS.md) |
| 6 octobre 2026 | HTTP/TLS — module 06 | Client socket brut, client structuré, statuts HTTP et certificat TLS | [Résumé HTTP](./Résumer/RESUME-HTTP-2026-10-06.md) |
| 9 octobre 2026 | Reconnaissance passive — module 07 | WHOIS, Certificate Transparency, DNS croisé, Shodan et tests mockés | [Résumé de reconnaissance passive](./Résumer/RESUME-RECON-PASSIVE-2026-10-09.md) |
| 12 octobre 2026 | Découverte d'hôtes — module 08 | TCP ping, statut de port, mode forcé et découverte sur petite plage | [Résumé discovery](./Résumer/RESUME-DISCOVERY-2026-10-12.md) |
| 13 octobre 2026 | Scan de ports — module 09 | Scan TCP connect séquentiel, états de ports, plages et tests simulés | [Résumé du scan](./Résumer/RESUME-SCAN-2026-10-13.md) |
| 14 octobre 2026 | Concurrence et performance — module 10 | Threads, asyncio, limitation de débit, réessais et benchmark | [Résumé performance](./Résumer/RESUME-SCAN-CONCURRENCE-2026-10-14.md) |
| 16 octobre 2026 | Identification de services — module 11 | Bannières, sondes en lecture, signatures HTTP/Redis/SSH et tests simulés | [Résumé services](./Résumer/RESUME-SERVICES-2026-10-16.md) |
| 19 octobre 2026 | Fingerprinting web — module 12 | Signaux HTTP, cookies, HTML, favicon mmh3, CDN/WAF et enrichissement du scan | [Résumé fingerprinting](./Résumer/RESUME-WEB-FINGERPRINT-2026-10-19.md) |
| 20 octobre 2026 | Inventaire de contenu web — module 13 | Wordlists, soft-404, extensions, débit borné et récursion à un niveau | [Résumé contenu web](./Résumer/RESUME-CONTENU-WEB-2026-10-20.md) |
| 21 octobre 2026 | Sous-domaines et virtual hosts — module 14 | Résolution de wordlist, filtre wildcard, comparaison d'en-têtes Host | [Résumé module 14](./Résumer/RESUME-SOUS-DOMAINES-VHOSTS-2026-10-21.md) |
| 21 octobre 2026 | Détection et orchestration — module 15 | Templates GET, rapports JSON, CLI bornée au labo et notification optionnelle | [Résumé module 15](./Résumer/RESUME-ORCHESTRATION-DETECTION-2026-10-21.md) |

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
- **Détail :** [RESUME-HTTP-2026-10-06.md](./Résumer/RESUME-HTTP-2026-10-06.md) et
  [commandes HTTP](./Résumer/RESUME-HTTP-COMMANDES-2026-10-06.md).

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
- **Détail :** [résumé passif](./Résumer/RESUME-RECON-PASSIVE-2026-10-09.md) et
  [commandes passives](./Résumer/RESUME-RECON-COMMANDES-2026-10-09.md).

## Synthèse

La progression va des noms et enregistrements DNS vers l'observation HTTP/TLS,
puis vers la collecte passive de données déjà publiées par des tiers. Elle
sépare l'observation de sources publiques des requêtes actives adressées à une
cible. Les tests DNS, HTTP et reconnaissance passive s'appuient sur des réponses
simulées afin de rester reproductibles sans dépendre d'Internet.

Les documents disponibles consignent trois séances datées, et non chaque jour
des deux semaines. Ajouter une entrée datée seulement lorsqu'une séance et son
travail peuvent être confirmés.

### 12 octobre — découverte d'hôtes

- **Objectif :** détecter les hôtes qui répondent avant d'entreprendre une
  énumération de ports, avec un TCP ping sans privilèges.
- **Travail réalisé :** implémentation d'une sonde TCP avec les états `OPEN`,
  `CLOSED` et `FILTERED`, filtrage `discover`, option `force=True` analogue à
  `-Pn`, tests unitaires simulés et test labo opt-in.
- **Pourquoi un RST suffit :** un refus TCP vient d'une pile réseau qui a reçu
  la tentative ; le port est fermé, mais la réponse prouve que l'hôte est
  joignable. En revanche, le silence ne prouve pas qu'il est absent, car un
  pare-feu peut filtrer les sondes.
- **Limite :** les sondes de découverte sont du trafic actif ; exécuter les
  validations d'intégration uniquement dans le réseau privé du labo.
- **Détail :** [résumé discovery](./Résumer/RESUME-DISCOVERY-2026-10-12.md) et
  [commandes du TP](./Résumer/RESUME-DISCOVERY-COMMANDES-2026-10-12.md).
- **Démo :** [DEMO mini scan](./DEMO%20mini%20scan.md) contient le déroulé
  intégral et les résultats réels obtenus dans le labo.

### 13 octobre — scan de ports

- **Objectif :** inventorier les états de ports TCP sur des hôtes autorisés,
  après une étape de découverte d'hôtes.
- **Travail réalisé :** implémentation de `ScanResult`, scan TCP connect
  séquentiel, ordre randomisé configurable et validation de ports simples ou
  de plages telles que `1-1000`.
- **Validation :** les tests simulent les réponses TCP et couvrent le parsing,
  l'ordre du scan, les états et le filtrage préalable par `discover`. Les
  commandes d'intégration restent limitées au réseau Docker du labo.
- **Limites :** le scan connect termine l'établissement de connexion et peut
  être journalisé par le service ; `FILTERED` indique qu'aucune réponse
  concluante n'a été reçue avant expiration du délai, pas que le port est
  nécessairement fermé.
- **Détail :** [résumé du scan](./Résumer/RESUME-SCAN-2026-10-13.md) et
  [commandes de validation](./Résumer/RESUME-SCAN-COMMANDES-2026-10-13.md).

### 14 octobre — concurrence et performance

- **Objectif :** accélérer les sondes I/O-bound tout en bornant le nombre de
  connexions simultanées et leur débit.
- **Travail réalisé :** ajout des modes `sequential`, `threaded` et `async`,
  d'un pool de threads, d'une sémaphore asyncio, d'une limite par défaut de
  100 sondes/s et d'un réessai des ports `FILTERED`.
- **Validation :** tests simulés pour les trois modes, le rate limiter et les
  réessais. Les mesures comparatives sont exécutées uniquement sur les
  services du labo Docker et documentées sans inventer de résultats.
- **À retenir :** la limite de débit s'applique aux trois modes ; elle borne le
  débit maximal et peut donc réduire l'accélération mesurée sur une cible qui
  répond rapidement. Le GIL ne bloque pas les gains des threads durant les
  attentes réseau.
- **Détail :** [résumé concurrence](./Résumer/RESUME-SCAN-CONCURRENCE-2026-10-14.md)
  et [guide des commandes](./Résumer/RESUME-SCAN-CONCURRENCE-COMMANDES-2026-10-14.md).

### 16 octobre — détection de services

- **Objectif :** identifier les protocoles et versions derrière les ports
  ouverts, sans se fier au numéro de port seul.
- **Travail réalisé :** lecture des bannières spontanées, sonde Redis `INFO
  server` en lecture, signatures SSH/Redis/FTP-SMTP, détection HTTP via `HEAD`
  et en-têtes `Server`, `X-Powered-By` et `Set-Cookie`.
- **Intégration :** `ScanResult.identify_services()` enrichit le résultat des
  seuls ports ouverts ; `scan_host(..., identify_open_ports=True)` active cette
  étape explicitement.
- **Validation :** tests simulés sans trafic réseau ; test d'intégration
  optionnel limité aux services Docker `web`, `web2` et `cache`.
- **Détail :** [résumé services](./Résumer/RESUME-SERVICES-2026-10-16.md) et
  [guide des commandes](./Résumer/RESUME-SERVICES-COMMANDES-2026-10-16.md).

### 19 octobre — fingerprinting web

- **Objectif :** étiqueter les technologies web d'après les indices exposés
  dans les réponses HTTP, sans chercher à contourner les protections.
- **Travail réalisé :** signatures d'en-têtes, cookies et HTML, hash favicon
  mmh3 conforme à la convention Shodan, détection indicative de CDN/proxy et
  intégration optionnelle aux services web ouverts du scan.
- **Validation :** tests simulés pour les signaux, les fixtures favicon et
  l'intégration `ScanResult`; vérification manuelle des hôtes web du labo.
- **Limite :** le mini-catalogue favicon contient des valeurs de test
  artificielles, pas des signatures de produits vérifiées.
- **Détail :** [résumé fingerprinting](./Résumer/RESUME-WEB-FINGERPRINT-2026-10-19.md)
  et [guide des commandes](./Résumer/RESUME-WEB-FINGERPRINT-COMMANDES-2026-10-19.md).

### 20 octobre — inventaire de contenu web

- **Objectif :** identifier des chemins probables dans le labo sans télécharger
  ni exploiter les ressources.
- **Travail réalisé :** chargement d'une wordlist, calibration soft-404,
  détection des codes intéressants et des redirections, extensions configurées,
  débit partagé et concurrence bornée ; récursion optionnelle à un seul niveau.
- **Validation :** `21 passed, 1 skipped` en tests unitaires ; test live limité
  à `web` réussi. Les essais ont trouvé `/admin/` (200), `/backup/` (403) et
  d'autres réponses du site. L'essai récursif a produit 9 résultats avec 909
  requêtes, sans dépasser la limite de configuration de 5 000.
- **Limite :** 403 signifie que l'accès est refusé ; la calibration code/taille
  est une heuristique et les résultats dépendent de la wordlist.
- **Détail :** [résumé contenu web](./Résumer/RESUME-CONTENU-WEB-2026-10-20.md)
  et [guide des commandes](./Résumer/RESUME-CONTENU-WEB-COMMANDES-2026-10-20.md).

### 21 octobre — sous-domaines et virtual hosts

- **Objectif :** comparer une wordlist DNS à une zone contrôlée et relever
  d'éventuels virtual hosts distincts sans sortir du réseau du labo.
- **Travail réalisé :** résolution A avec détection wildcard, ajout optionnel
  des noms Certificate Transparency, comparaison HTTP par variations de
  l'en-tête `Host`, wordlists et nombre de candidats bornés.
- **Validation :** les réponses du DNS `labo.test` ont révélé sept noms de la
  wordlist. Le serveur HTTP factice n'a pas produit de virtual host différent.
  Les opérations actives sont limitées au labo.
- **Limite :** le code, la taille et le hash de réponse constituent une
  heuristique ; une page par défaut partagée ne permet pas de conclure qu'aucun
  vhost n'existe.
- **Détail :** [résumé module 14](./Résumer/RESUME-SOUS-DOMAINES-VHOSTS-2026-10-21.md)
  et [guide des commandes](./Résumer/RESUME-SOUS-DOMAINES-VHOSTS-COMMANDES-2026-10-21.md).

### 21 octobre — détection et orchestration CLI

- **Objectif :** relier les étapes existantes dans une commande d'analyse
  reproductible et produire des résultats lisibles et structurés.
- **Travail réalisé :** moteur YAML en GET uniquement, rapports JSON et
  résumés texte, scan combiné CLI, notification Discord opt-in limitée au
  résumé. Les cibles CLI restent confinées au labo ; la reconnaissance
  passive externe est omise pour ces cibles locales.
- **Validation :** le scan de `web:80` a produit un rapport JSON avec nginx,
  fingerprint web et chemins du labo. La suite complète a passé `133 tests`,
  avec 5 tests opt-in ignorés.
- **Limite :** le template `.git/HEAD` constate une réponse et ne tente pas
  d'accéder à d'autres chemins ni d'exploiter le dépôt.
- **Détail :** [résumé module 15](./Résumer/RESUME-ORCHESTRATION-DETECTION-2026-10-21.md)
  et [guide des commandes](./Résumer/RESUME-ORCHESTRATION-DETECTION-COMMANDES-2026-10-21.md).
