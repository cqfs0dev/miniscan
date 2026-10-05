# Guide complet — exercices DNS

Ce guide décrit les manipulations nécessaires pour faire les exercices :
résolution de plusieurs types d'enregistrements, résolution du nom `web` dans
le labo, recherche inverse PTR et tests automatisés. Les requêtes vers des
domaines publics nécessitent un accès Internet ; les tests unitaires, eux,
utilisent des réponses simulées et restent indépendants du réseau.

> À utiliser uniquement sur le labo fourni et sur des domaines publics pour de
> simples requêtes DNS.

## 1. Ouvrir le projet et démarrer le labo

Les commandes ci-dessous sont à lancer dans un terminal **WSL/Ubuntu**, depuis
la racine du dépôt `miniscan` :

```bash
cd ~/offscan-internship-project/miniscan
pwd
```

`pwd` doit afficher un chemin qui se termine par
`offscan-internship-project/miniscan`.

Démarrer le réseau privé et ses conteneurs :

```bash
docker compose -f labo/docker-compose.yml up -d --build
docker compose -f labo/docker-compose.yml ps
```

La sortie de `ps` doit montrer les services du labo en état `Up`, en particulier
`scanner`, `web` et `dns`. Le conteneur scanner monte le dépôt dans `/work`.
Entrer dans le conteneur :

```bash
docker compose -f labo/docker-compose.yml exec scanner bash
cd /work
```

Les étapes qui suivent se font depuis ce shell, sauf quand il est précisé
« depuis WSL ». Pour quitter le conteneur et revenir au terminal WSL :

```bash
exit
```

Si les outils de test ne sont pas disponibles dans le conteneur, installer les
dépendances de développement depuis `/work` :

```bash
pip install -e ".[dev]"
```

## 2. Compléter et afficher les enregistrements

La fonction `resolve_records` se trouve dans `miniscan/resolve/dns.py`. Elle
crée un résolveur dnspython, applique le délai d'attente puis interroge chaque
type demandé. Elle renvoie un dictionnaire de listes de chaînes, par exemple
`{"A": ["adresse"], "TXT": ["texte"]}`. Un type sans réponse donne une liste
vide. Un nom inexistant (`NXDOMAIN`) devient une `ValueError`; une panne ou un
timeout DNS est propagé plutôt que présenté à tort comme une absence de
données.

La liste utilisée par défaut est `A`, `AAAA`, `CNAME`, `NS`, `MX`, `TXT`.
L'exécution du module affiche `A`, `CNAME` et `TXT` pour trois domaines publics :

```bash
python -m miniscan.resolve.dns
```

Pour choisir les domaines ou les types explicitement, lancer une courte
commande Python depuis `/work` :

```bash
python -c 'from pprint import pprint; from miniscan.resolve.dns import resolve_records; [ (print(name), pprint(resolve_records(name, rtypes=("A", "AAAA", "CNAME", "MX", "TXT")))) for name in ("example.com", "github.com", "cloudflare.com") ]'
```

On peut aussi interroger un type précis avec `dig` :

```bash
dig example.com A +short
dig example.com TXT +short
dig www.github.com CNAME +short
dig github.com MX +short
dig cloudflare.com TXT +short
```

Notes pour lire les résultats :

- `A` donne des adresses IPv4 ; `AAAA` donne des adresses IPv6.
- `CNAME` désigne le nom canonique vers lequel un alias pointe. Par exemple,
  `www.github.com` renvoie `github.com.`.
- `MX` liste les serveurs de messagerie et leurs priorités.
- `TXT` peut contenir une politique SPF, qui décrit les serveurs autorisés à
  envoyer des courriels pour le domaine, ou des chaînes de validation de
  services tiers. Ces valeurs donnent des indices sur la configuration, mais
  ne prouvent pas qu'un compte ou un service est accessible.

Observations relevées le 5 octobre 2026 :

- `example.com TXT` contient `v=spf1 -all` : aucun expéditeur n'est autorisé
  par cette politique SPF.
- `cloudflare.com TXT` publie une politique SPF avec plusieurs sources
  (`include`) et `-all`, qui indique un rejet des sources non autorisées par
  les destinataires appliquant SPF.
- `www.github.com CNAME` pointe vers `github.com.` : `www` est un alias, pas
  une adresse IP publiée directement sous ce nom.
- La requête `github.com A` a renvoyé `140.82.121.4` lors de cette vérification.
  Les adresses peuvent changer et plusieurs réponses sont possibles.

Pour afficher rapidement une réponse TXT utile à commenter :

```bash
dig example.com TXT +short
```

Dans le compte rendu d'exercice, noter le type interrogé, la valeur obtenue et
ce que cette valeur suggère (par exemple SPF ou validation d'un service).
Ne pas recopier les jetons de vérification comme s'il s'agissait de mots de
passe : ce sont généralement des preuves de configuration DNS.

## 3. Résoudre `web` et développer la cible

Dans le réseau Docker, `web` est le nom du service défini dans
`labo/docker-compose.yml` et son adresse configurée est `172.28.0.20`. Vérifier
la résolution depuis le conteneur `scanner` :

```bash
getent hosts web
```

Résultat observé :

```text
172.28.0.20     web
```

La fonction `expand_targets` du fichier `net/targets.py` accepte maintenant
les trois formes suivantes :

- une IP : elle est renvoyée seule ;
- un CIDR : les hôtes utilisables sont renvoyés, avec une limite de
  `MAX_ADDRESSES` ;
- un nom : `resolve_a` demande les adresses IPv4, puis les renvoie après
  validation.

Tester l'exercice Python :

```bash
python -c 'from net.targets import expand_targets; print(expand_targets("web"))'
```

Le résultat attendu contient `172.28.0.20`. Les adresses réelles peuvent
dépendre de la configuration du réseau Docker si le sous-réseau du labo a été
modifié.

Si `web` ne se résout pas, vérifier que le conteneur est démarré et exécuter la
commande depuis `scanner`, qui partage le réseau Docker du labo :

```bash
docker compose -f labo/docker-compose.yml ps
docker compose -f labo/docker-compose.yml exec scanner getent hosts web
```

## 4. Faire une résolution inverse PTR

Une résolution inverse transforme une IP en nom au moyen d'un enregistrement
`PTR`. La fonction `reverse` de `miniscan/resolve/dns.py` construit le nom
inverse avec `dns.reversename.from_address`, interroge le type `PTR` et renvoie
les noms trouvés. Si aucun PTR n'existe (`NXDOMAIN` ou `NoAnswer`), elle renvoie
une liste vide.

Tester la fonction sur l'IP publique de Google DNS, en interrogeant directement
son serveur DNS :

```bash
python -c 'from miniscan.resolve.dns import reverse; print(reverse("8.8.8.8", nameservers=["8.8.8.8"]))'
```

La réponse observée est `['dns.google.']`. La même vérification avec `dig` :

```bash
dig @8.8.8.8 -x 8.8.8.8 +short
```

Le serveur DNS explicite est important dans ce labo : le résolveur embarqué de
Docker n'avait pas renvoyé de PTR pour cette adresse, alors que la requête
adressée directement à `8.8.8.8` renvoie `dns.google.`. Une réponse PTR peut
être absente ou différente pour d'autres IP ; le résultat dépend du DNS
autoritaire et peut évoluer.

Le paramètre optionnel `nameservers` permet de choisir ce serveur. Sans lui,
dnspython utilise la configuration DNS de l'environnement :

```bash
python -c 'from miniscan.resolve.dns import reverse; print(reverse("8.8.8.8"))'
```

## 5. Exécuter les tests automatisés

Les tests se trouvent dans `tests/test_dns.py` et `tests/test_targets.py`. Ils
remplacent le résolveur réel par un résolveur factice et fournissent des
réponses fixes. Ainsi, aucun accès Internet ni DNS Docker n'est requis pour les
tests unitaires.

Depuis le conteneur, à la racine du projet `/work` :

```bash
python -m pytest -q tests/test_dns.py tests/test_targets.py
```

Résultat observé :

```text
10 passed
```

Ces tests vérifient :

- la conversion des réponses DNS en listes de chaînes et la liste vide pour
  un type sans réponse ;
- le délai de résolution et la transformation d'un `NXDOMAIN` en `ValueError` ;
- la propagation d'une erreur de serveur DNS ;
- la conversion IP vers nom PTR et l'absence de PTR ;
- l'utilisation du serveur DNS choisi pour `reverse` ;
- l'expansion d'un nom d'hôte, la gestion d'une absence d'adresse, les limites
  de taille et le maintien des comportements IP/CIDR.

Vérifier également le formatage et les erreurs courantes :

```bash
ruff check miniscan/resolve/dns.py net/targets.py tests/test_dns.py tests/test_targets.py
git diff --check
```

Résultats observés : Ruff affiche `All checks passed!` et `git diff --check`
n'affiche rien lorsqu'il n'y a pas d'erreur d'espacement.

## 6. Récapitulatif des fichiers modifiés pour l'exercice

- `miniscan/resolve/dns.py` : résolution multi-types, raccourci IPv4,
  résolution PTR et démonstration des requêtes publiques.
- `net/targets.py` : résolution des noms d'hôte par DNS avec garde-fou de
  taille, sans changer le traitement des IP/CIDR.
- `tests/test_dns.py` : tests DNS simulés et indépendants du réseau.
- `tests/test_targets.py` : tests de résolution des cibles simulés.
- `EXERCICE-DNS.md` : ce guide des manipulations, commandes et résultats.

Arrêter les conteneurs lorsque le labo n'est plus utilisé (commande depuis
WSL, après `exit` du conteneur) :

```bash
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml down
```
