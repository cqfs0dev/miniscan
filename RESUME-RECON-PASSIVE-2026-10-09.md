# Résumé — reconnaissance passive — 9 octobre 2026

## Objectif

Mettre en œuvre la collecte d'informations publiques sans sonder directement la
cible : WHOIS, journaux Certificate Transparency (CT) de crt.sh, DNS public et
bases de scans tiers.

La procédure reproductible et les commandes employées se trouvent dans
[RESUME-RECON-COMMANDES-2026-10-09.md](./RESUME-RECON-COMMANDES-2026-10-09.md).

## Distinction passif / actif

- **Passif** : consulter des informations déjà détenues par des tiers ou
  publiées dans des bases publiques (WHOIS, journaux CT, moteurs de recherche,
  archives, Shodan/Censys). Cela ne signifie pas que les données sont exactes,
  récentes ou que leur consultation autorise une action ultérieure.
- **DNS public** : interroger un résolveur pour les noms observés. La requête
  est envoyée au résolveur DNS, et non à l'hôte Web ciblé. Cette étape reste
  une requête réseau ; elle ne constitue pas une autorisation de scanner les
  adresses obtenues.
- **Actif** : envoyer directement des requêtes ou des sondes aux systèmes
  ciblés (par exemple requêtes HTTP, balayage de ports ou brute force DNS).
  Réserver ces actions au labo isolé ou à un périmètre explicitement autorisé.

Sources passives vues pendant l'exercice :

1. WHOIS/RIR : enregistrement du domaine ou allocation réseau, bureau
   d'enregistrement, organisation, plage et ASN.
2. Certificate Transparency/crt.sh : noms présents dans les certificats
   publiquement journalisés ; un certificat peut inclure plusieurs SAN.
3. DNS public : association actuelle entre un nom et des adresses, alias ou
   serveurs de messagerie.
4. Shodan/Censys : observations de scans Internet réalisés par des tiers,
   comprenant selon les cas des ports, bannières, technologies et dates de
   dernière observation.
5. Moteurs de recherche et archives Web : pages et versions antérieures déjà
   indexées par des services tiers.

Les données d'enregistrement des domaines sont souvent partiellement masquées
ou remplacées par des coordonnées de service/proxy, en raison des règles de
protection de la vie privée, des choix des registrars et du RGPD. Le WHOIS
d'une adresse IP décrit généralement l'allocation opérateur/organisation
auprès d'un registre Internet régional (RIR) et son ASN, et non l'identité de
l'utilisateur final.

## Modifications réalisées

### `miniscan/recon/passive.py`

- `whois_domain(domain)` valide son argument, utilise `whois` sans shell,
  limite l'attente à 15 secondes, retourne stdout et signale explicitement
  l'absence de l'exécutable, un dépassement de délai ou une erreur WHOIS.
- `subdomains_from_crtsh(domain, timeout)` consulte uniquement l'API de
  `crt.sh`, avec un User-Agent explicite et un délai d'attente.
- Le parseur prend en charge plusieurs noms séparés par des lignes dans
  `name_value`, retire le préfixe wildcard `*.`, passe les noms en minuscules,
  retire les points finaux, limite les résultats au domaine demandé et
  déduplique dans un `set`.
- Les erreurs HTTP/JSON du service tiers sont journalisées et renvoient un
  ensemble vide ; ce résultat signifie que la collecte n'a pas fourni de noms,
  pas qu'il n'en existe aucun.
- `passive_report(domain)` combine le domaine normalisé, un extrait WHOIS
  borné à 2 000 caractères et les noms CT triés dans une structure
  sérialisable en JSON.
- `passive_reports(domains, delay_seconds)` sépare les collectes multi-domaines
  par une pause configurable (1 seconde par défaut), pour ménager crt.sh.
- Le module peut afficher les noms CT d'un domaine ou un rapport JSON via ses
  arguments de ligne de commande.

### `tests/test_passive.py`

Huit tests simulés couvrent les noms CT multilignes/wildcard/doublons et le
filtrage de domaine, les erreurs HTTP/JSON, l'appel WHOIS sans shell,
l'exécutable manquant, le délai d'attente, la sérialisation du rapport et la
pause entre domaines. Aucun test ne requiert d'accès Internet.

## Vérifications exécutées le 9 octobre 2026

- `whois example.com` a répondu : nom `EXAMPLE.COM`, registre/registrar
  réservé par l'IANA, serveurs DNS Cloudflare et statut DNSSEC signé.
- `whois 1.1.1.1` a donné `netname: APNIC-LABS` et `origin: AS13335`.
- Les résolutions via `resolve_records` ont renvoyé une adresse A pour
  `github.com`, des adresses A pour `www.github.com` et le CNAME
  `github.com.` pour `www.github.com`.
- La page publique Shodan de `1.1.1.1` a affiché notamment l'organisation
  APNIC Research and Development, Cloudflare comme ISP, ASN AS13335, des noms
  d'hôte et des ports observés. Ce sont des observations de Shodan, pas un scan
  exécuté dans le cadre de l'exercice.
- L'API crt.sh a renvoyé **HTTP 502 Bad Gateway** pour les requêtes de test.
  Par conséquent, aucune liste CT live n'a pu être comparée avec le pipeline
  Bash pendant cette séance. Le parsing a été validé par des réponses JSON
  fixes dans les tests.
- `pytest tests/test_passive.py tests/test_dns.py tests/test_targets.py` :
  **18 tests passés** ; Ruff : **All checks passed!**

## Protection des données

Un résultat OSINT public peut néanmoins contenir des données personnelles.
Appliquer la minimisation : ne conserver que les éléments nécessaires à
l'exercice, limiter la durée de conservation, ne pas republier d'adresses
personnelles ou de jetons de validation, et ne pas transformer une découverte
publique en tentative d'accès. Les noms CT et résultats Shodan sont des indices
à vérifier dans un cadre autorisé, non une permission d'interagir avec les
hôtes.
