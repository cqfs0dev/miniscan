# Bilan des deux premières semaines — reconnaissance passive

## Périmètre du bilan

Ce bilan organise les activités actuellement consignées dans le dépôt autour
de la reconnaissance réseau/web et de la collecte passive. Les comptes rendus
disponibles donnent trois dates certaines — 5, 6 et 9 octobre 2026. Ils ne
permettent pas de reconstituer les activités de chaque journée de deux semaines
complètes ; aucune séance non documentée n'est inventée ici.

Pour le journal chronologique, voir [JOURNAL.md](../JOURNAL.md). Les manipulations
complètes sont détaillées dans les comptes rendus DNS, HTTP et reconnaissance
passive liés ci-dessous.

## Semaine 1 — bases de résolution et d'observation

### DNS — 5 octobre

Le travail DNS a porté sur les types A, AAAA, CNAME, NS, MX et TXT, sur la
résolution inverse PTR et sur la conversion du nom de service `web` en adresse
du labo. Les cas d'absence, de nom inexistant et d'erreur du résolveur sont
distingués ; des réponses fixes sont utilisées dans les tests pour éviter une
dépendance au réseau.

Compte rendu : [EXERCICE-DNS.md](../EXERCICE-DNS.md).

### HTTP et TLS — 6 octobre

La séance a relié les notions de protocole à une implémentation concrète :
requête HEAD brute au-dessus de TCP, sonde HTTP avec `requests`, extraction
d'en-têtes utiles, statuts et inspection SAN d'un certificat TLS avec SNI.
Dans le labo, les pages `/` et `/admin/` ont répondu 200, tandis que
`/inexistant` a répondu 404. L'en-tête `X-Powered-By` illustre les informations
de fingerprinting publiées par un serveur.

Comptes rendus : [résumé HTTP](./RESUME-HTTP-2026-10-06.md) et
[journal des commandes HTTP](./RESUME-HTTP-COMMANDES-2026-10-06.md).

## Semaine 2 — reconnaissance passive

### Sources publiques — 9 octobre

La séance a comparé plusieurs sources et leur portée :

- **WHOIS/RIR** : enregistrement du domaine ou allocation IP, organisation et
  ASN ; les coordonnées de titulaires de domaines peuvent être masquées.
- **Certificate Transparency** : noms qui apparaissent dans les certificats
  journalisés publiquement.
- **DNS public** : associations actuelles de noms, adresses et alias ; c'est
  une requête au résolveur, pas une autorisation de sonder l'hôte.
- **Shodan/Censys** : résultats de scans réalisés et archivés par le tiers ;
  ils peuvent être périmés.
- **Moteurs de recherche et archives** : contenu déjà indexé ou archivé.

Les commandes WHOIS sur `example.com` et `1.1.1.1` ont été exécutées. Les
résultats notables pour l'IP étaient `APNIC-LABS` et `AS13335`. La fiche
Shodan consultée pour `1.1.1.1` affichait l'organisation, l'opérateur,
l'ASN, des noms d'hôte et des ports déjà observés.

### Implémentation et limites observées

Le collecteur `miniscan/recon/passive.py` fournit les fonctions WHOIS,
l'extraction/normalisation des noms crt.sh et la production d'un rapport
sérialisable en JSON. Il emploie un User-Agent explicite, des délais
d'attente et une temporisation entre domaines. Les tests de parsing et de
rapport sont mockés pour ne pas dépendre d'un service externe.

Pendant la séance, crt.sh renvoyait HTTP 502. Il n'a donc pas été possible
d'obtenir ou de comparer une liste réelle de sous-domaines avec le pipeline
Bash ; le résultat vide est traité comme une collecte indisponible, pas comme
la preuve qu'aucun sous-domaine n'existe. La démarche correcte est de réessayer
plus tard, avec modération.

Compte rendu : [résumé de reconnaissance passive](./RESUME-RECON-PASSIVE-2026-10-09.md)
et [commandes de reconnaissance passive](./RESUME-RECON-COMMANDES-2026-10-09.md).

## Bonnes pratiques retenues

1. Commencer par les sources tierces et publiques, puis vérifier les noms avec
   prudence ; ne pas transformer une découverte en accès direct.
2. Limiter le volume de collecte, utiliser des délais et identifier le client.
3. Distinguer absence de donnée, erreur du service externe et réponse négative.
4. Considérer les résultats comme datés et contextuels.
5. Appliquer la minimisation des données personnelles et ne pas conserver les
   éléments inutiles.
6. Réserver les essais actifs au labo isolé ou à un périmètre explicitement
   autorisé.

## Validation consignée

- Les tests DNS/cibles et de reconnaissance passive ont été exécutés avec
  réponses simulées ; 18 tests ciblés étaient passés le 9 octobre.
- Les tests HTTP et le test d'intégration au labo sont documentés séparément
  dans le compte rendu du 6 octobre.
- Le lint Ruff a été exécuté sur les modules et tests modifiés.
- La collecte live CT reste à retester lorsque crt.sh répondra normalement.

## Fichiers concernés

- [JOURNAL.md](../JOURNAL.md) : chronologie des séances confirmées et liens.
- [EXERCICE-DNS.md](../EXERCICE-DNS.md) : résolution DNS et PTR.
- [RESUME-HTTP-2026-10-06.md](./RESUME-HTTP-2026-10-06.md) et
  [RESUME-HTTP-COMMANDES-2026-10-06.md](./RESUME-HTTP-COMMANDES-2026-10-06.md) :
  HTTP/TLS et commandes.
- [RESUME-RECON-PASSIVE-2026-10-09.md](./RESUME-RECON-PASSIVE-2026-10-09.md) et
  [RESUME-RECON-COMMANDES-2026-10-09.md](./RESUME-RECON-COMMANDES-2026-10-09.md) :
  collecte passive et commandes.

## À compléter

- Ajouter les séances précédant le 5 octobre seulement si leurs dates et
  activités sont confirmées.
- Refaire les commandes crt.sh lorsque le service tiers sera disponible ;
  consigner l'heure et les résultats actualisés.
- Compléter le bilan avec les retours personnels de stage (durée, difficultés
  rencontrées, compétences acquises) plutôt que de les déduire des seuls tests.
