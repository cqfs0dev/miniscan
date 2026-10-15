# Reconnaissance passive — commandes et manipulations — 9 octobre 2026

Ce guide décrit les commandes du TP, leur exécution, et les résultats observés.
Les requêtes WHOIS, crt.sh et Shodan portent sur des données publiques et ne
doivent pas être confondues avec une autorisation de sonder directement une
cible.

## 1. Démarrer le labo

Dans un terminal WSL/Ubuntu, depuis la racine du dépôt :

```bash
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml up -d --build
docker compose -f labo/docker-compose.yml ps
docker compose -f labo/docker-compose.yml exec scanner bash
cd /work
```

Si `pytest` ou `ruff` ne sont pas disponibles dans un nouveau conteneur,
installer ces outils de développement pour la session :

```bash
pip install pytest ruff
```

La configuration Docker inclut déjà `whois`, `curl` et `dnsutils` (`dig`).
Pendant cette validation, le labo avait été arrêté ; il a été redémarré avec
`up -d --build`. Les outils de test manquants ont été installés dans le
conteneur courant, sans modifier le manifeste ni le Dockerfile.

## 2. WHOIS du domaine et d'une IP

WHOIS du domaine, en limitant l'affichage aux 40 premières lignes :

```bash
whois example.com | sed -n '1,40p'
```

Résultat observé : le WHOIS indique `EXAMPLE.COM`, un enregistrement réservé
par l'IANA, deux serveurs DNS Cloudflare et une délégation DNSSEC signée.
`example.com` est un domaine réservé aux exemples pédagogiques ; il ne permet
pas de tirer de conclusion sur la visibilité habituelle des données d'un
titulaire de domaine réel.

WHOIS de l'adresse publique `1.1.1.1` :

```bash
whois 1.1.1.1 | grep -iE "netname|org|origin"
```

Résultats observés dans les champs filtrés : `netname: APNIC-LABS` et
`origin: AS13335`. Le nom réseau et l'ASN identifient l'organisation/allocation
réseau, pas nécessairement la personne qui utilise une machine derrière cette
adresse. La commande peut être limitée en temps si le serveur WHOIS tarde :

```bash
timeout 20 whois 1.1.1.1 | grep -i netname
timeout 20 whois 1.1.1.1 | grep -i origin
```

## 3. Sous-domaines depuis Certificate Transparency

Le pipeline de l'énoncé interroge l'API JSON de crt.sh et affiche les valeurs
`name_value` distinctes :

```bash
curl -s "https://crt.sh/?q=%25.example.com&output=json" \
  | python3 -c "import sys,json;print('\n'.join(sorted({e['name_value'] for e in json.load(sys.stdin)})))" \
  | head
```

Une version qui compte les lignes/noms uniques sans masquer les erreurs HTTP :

```bash
curl -fsS --max-time 30 "https://crt.sh/?q=%25.github.com&output=json" \
  | python3 -c "import sys,json; names={line.strip().lower() for e in json.load(sys.stdin) for line in e.get('name_value','').splitlines() if line.strip()}; print('\n'.join(sorted(names))); print('Total:',len(names))"
```

La fonction implémentée peut être testée sur la même source :

```bash
python -m miniscan.recon.passive github.com
```

Le rapport combiné WHOIS + CT au format JSON s'obtient avec :

```bash
python -m miniscan.recon.passive --report example.com
```

Le 9 octobre 2026, crt.sh renvoyait `502 Server Error: Bad Gateway` aux appels
effectués pour `example.com` et `github.com`. Le pipeline Bash exact ne peut
donc pas produire son JSON tant que le service renvoie cette erreur ; le
collecteur Python journalise l'erreur et retourne un set vide. **Ce set vide
ne prouve pas qu'il n'y a pas de sous-domaines.** Ne pas comparer une liste live
à une réponse absente. Réessayer plus tard, en évitant de relancer rapidement
des requêtes répétées :

```bash
sleep 2
python -m miniscan.recon.passive github.com
```

Le parsing a été comparé à des entrées simulées dans les tests : plusieurs
lignes par certificat, wildcard `*.`, casse, point terminal, doublons et noms
hors domaine sont couverts. Cela valide le parseur, mais pas la disponibilité
actuelle de crt.sh.

## 4. DNS croisé des noms

Lorsque crt.sh retourne des noms, les résoudre sans envoyer de requête HTTP aux
hôtes :

```bash
python -c 'from miniscan.resolve.dns_custom import resolve_records; print(resolve_records("www.github.com", rtypes=("A", "CNAME"))); print(resolve_records("github.com", rtypes=("A", "CNAME")))'
```

Résultats observés le 9 octobre 2026 : `www.github.com` renvoyait le CNAME
`github.com.` et des adresses IPv4 ; `github.com` renvoyait une adresse IPv4.
Ces résultats DNS varient avec le temps et la localisation du résolveur.

Équivalent manuel :

```bash
dig www.github.com CNAME +short
dig www.github.com A +short
dig github.com A +short
```

Comme crt.sh était indisponible pendant cette séance, `www.github.com` sert
uniquement d'exemple connu de résolution croisée ; il n'a pas été présenté
comme un nom obtenu par la collecte CT du jour.

## 5. Consulter une base de scans tierce

Ouvrir dans un navigateur la fiche publique Shodan de l'IP utilisée pour
l'exercice WHOIS :

```text
https://www.shodan.io/host/1.1.1.1
```

La page était consultable sans lancer de scan depuis le labo. Elle affichait
entre autres l'organisation APNIC Research and Development, l'ISP Cloudflare,
l'ASN AS13335, des noms d'hôte/domaines et des ports déjà observés par Shodan.
Les données appartiennent à l'index public du tiers ; elles peuvent être
anciennes et ne démontrent pas qu'un service répond actuellement. Ne pas
tester soi-même les ports sur une cible sans autorisation.

Shodan et Censys sont des sources de données de scan collectées par des tiers.
La consultation de leurs résultats est passive du point de vue de la cible,
mais elle n'accorde aucune autorisation d'accès.

## 6. Tests sans dépendance au réseau

Les tests remplacent `requests.get` et WHOIS par des réponses simulées. Les
lancer depuis `/work` :

```bash
python -m pytest -q tests/test_passive.py
python -m pytest -q tests/test_passive.py tests/test_dns.py tests/test_targets.py
ruff check miniscan/recon/passive.py tests/test_passive.py
git diff --check
```

Résultats observés : **8 tests passés** pour le module passif, **18 tests
passés** pour les tests passifs/DNS/cibles, Ruff `All checks passed!` et aucune
erreur `git diff --check`.

## 7. Modifications effectuées

- `miniscan/recon/passive.py` : ajout du wrapper WHOIS avec délai/erreurs,
  extraction et normalisation des noms CT avec User-Agent et timeout, création
  d'un rapport JSON, temporisation configurable entre domaines et commandes
  d'exécution de démonstration.
- `tests/test_passive.py` : tests mockés WHOIS/HTTP, parsing de certificats,
  erreurs et temporisation.
- `RESUME-RECON-PASSIVE-2026-10-09.md` : synthèse de l'exercice, des sources et
  des résultats.
- `RESUME-RECON-COMMANDES-2026-10-09.md` : commandes détaillées et résultats
  observés.

Pour sortir du conteneur et arrêter le labo :

```bash
exit
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml down
```
