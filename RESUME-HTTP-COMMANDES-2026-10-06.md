# HTTP — manipulations et commandes du 6 octobre 2026

Ce journal donne les commandes à exécuter dans l'ordre, les changements
apportés et les résultats attendus ou observés. Le code source est dans
`miniscan/http_custom/`, et l'environnement de démonstration est le réseau privé de
`labo/docker-compose.yml`.

## A. Ouvrir et démarrer le labo

Depuis un terminal WSL/Ubuntu, se placer à la racine du dépôt :

```bash
cd ~/offscan-internship-project/miniscan
pwd
```

Démarrer les conteneurs et vérifier qu'ils sont actifs :

```bash
docker compose -f labo/docker-compose.yml up -d --build
docker compose -f labo/docker-compose.yml ps
```

Entrer dans le conteneur scanner. Les commandes des sections B à G sont à
lancer dans ce conteneur :

```bash
docker compose -f labo/docker-compose.yml exec scanner bash
cd /work
```

Le volume Docker monte le projet dans `/work`. Le service `web` est joignable
par son nom DNS Docker `web` depuis le scanner.

## B. Examiner manuellement la requête et la réponse

Afficher les détails de la requête/réponse avec `curl -v`. La redirection shell
envoie le corps de réponse vers `/dev/null`, mais conserve les informations
verboses sur la sortie d'erreur :

```bash
curl -v http://web/ 1>/dev/null
```

Demander seulement les en-têtes avec `HEAD` :

```bash
curl -I http://web/
```

Lors de la vérification, la réponse contenait :

```text
HTTP/1.1 200 OK
Server: nginx/1.27.5
Content-Type: text/html
X-Powered-By: Labo-CMS/1.3
```

`Server` révèle Nginx et sa version déclarée ; `Content-Type` indique ici un
document HTML ; `X-Powered-By` est un en-tête de fingerprinting volontairement
ajouté par le labo.

Demander les méthodes avec `OPTIONS` :

```bash
curl -s -X OPTIONS -i http://web/
```

Résultat observé : `HTTP/1.1 405 Not Allowed`, sans en-tête `Allow`. Le service
ne fournit donc pas la liste des méthodes acceptées via cette requête.

## C. Comparer les codes de statut

Afficher uniquement le statut pour la racine, la page d'administration et un
chemin absent :

```bash
curl -o /dev/null -s -w "%{http_code}\n" http://web/
curl -o /dev/null -s -w "%{http_code}\n" http://web/admin/
curl -o /dev/null -s -w "%{http_code}\n" http://web/inexistant
```

Résultats observés, dans le même ordre :

```text
200
200
404
```

`/admin/` existe dans le site du labo. `/inexistant` renvoie `404`, cas qui
permet de distinguer une ressource absente d'une page accessible.

## D. Essayer un autre `Host`

Envoyer une requête à la même cible `web`, mais avec une valeur `Host`
différente :

```bash
curl -s -H "Host: autresite.labo" http://web/
```

Le résultat observé est encore la page d'accueil par défaut. Le serveur reçoit
bien le nom virtuel, mais le labo ne déclare pas de site différent pour
`autresite.labo` ; Nginx sert donc le site par défaut.

## E. Inspecter un certificat HTTPS public

Le service `web` du labo est en HTTP simple. Depuis le conteneur scanner, une
connexion TLS publique peut être examinée avec OpenSSL :

```bash
echo | openssl s_client -connect example.com:443 -servername example.com 2>/dev/null \
  | openssl x509 -noout -subject -issuer -ext subjectAltName
```

Lire les champs suivants :

- `subject` : identité déclarée dans le certificat ;
- `issuer` : autorité qui a signé le certificat ;
- `X509v3 Subject Alternative Name` : noms DNS couverts par le certificat.

Le nom `example.com` passé à `-servername` est envoyé en SNI lors de la
négociation TLS. La commande dépend de la connectivité Internet et de la
validation TLS du serveur consulté ; si OpenSSL n'affiche aucun certificat,
réessayer depuis un réseau autorisant les connexions HTTPS sortantes.

La fonction Python qui collecte les seuls SAN DNS est testable avec :

```bash
python -c 'from miniscan.http_custom.client import get_certificate_sans; print(get_certificate_sans("https://example.com/"))'
```

Elle vérifie le certificat avec les autorités de confiance configurées sur le
système. Une erreur de connexion, de certificat ou de DNS est remontée au lieu
d'être transformée en liste vide.

## F. Implémentation et comparaison des deux clients

### Client socket brut

Le fichier `miniscan/http_custom/raw.py` prépare une requête textuelle HTTP/1.0 :

```text
HEAD / HTTP/1.0
Host: web

```

La fonction `http_head_raw` connecte une socket TCP, envoie cette requête,
accumule les blocs reçus jusqu'à fermeture du serveur, puis décode la réponse
en ISO-8859-1. Pour l'exécuter :

```bash
python -m miniscan.http_custom.raw
```

La sortie attendue inclut la ligne `HTTP/1.1 200 OK` et les en-têtes envoyés
par Nginx. Le programme rejette les chemins ne commençant pas par `/` et les
retours à la ligne dans le chemin ou dans le nom d'hôte.

### Client structuré avec `requests`

Le fichier `miniscan/http_custom/client.py` contient `probe_http`. Il envoie une
requête `HEAD` par défaut avec un `User-Agent` qui identifie miniscan et ne
suit pas automatiquement les redirections. Il ne garde que les en-têtes
`Server`, `X-Powered-By`, `Content-Type`, `Location` et `Set-Cookie`.

Exécuter sa démonstration :

```bash
python -m miniscan.http_custom.client
```

Résultat observé :

```text
{
  'final_url': 'http://web/',
  'headers': {
    'Content-Type': 'text/html',
    'Server': 'nginx/1.27.5',
    'X-Powered-By': 'Labo-CMS/1.3'
  },
  'status': 200
}
```

En cas de timeout ou d'erreur de connexion, le résultat contient `status:
None` et le champ `error`. Une redirection éventuelle demeure visible comme
son statut `3xx` et son en-tête `Location`.

### Fonction `get_status`

`get_status(url)` renvoie le statut obtenu par une requête `HEAD`. Vérifier les
trois chemins demandés :

```bash
python -c 'from miniscan.http_custom.client import get_status; print(get_status("http://web/"), get_status("http://web/admin/"), get_status("http://web/inexistant"))'
```

Résultat observé :

```text
200 200 404
```

## G. Tests automatisés

Les tests unitaires utilisent des réponses et sockets simulées ; ils peuvent
être exécutés sans accès Internet et sans démarrer le labo :

```bash
python -m pytest -q tests/test_http.py
```

Résultat observé :

```text
8 passed, 1 skipped
```

Le test ignoré est l'intégration au labo. Pour l'inclure, garder le labo en
marche et définir l'URL avant le lancement des tests :

```bash
MINISCAN_HTTP_URL=http://web/ python -m pytest -q tests/test_http.py
```

Résultat observé dans le conteneur scanner :

```text
9 passed
```

Le test intégré vérifie le statut `200`, la présence de l'en-tête `Server`,
ainsi que les statuts `200` sur `/admin/` et `404` sur `/inexistant`.

Vérifier le style et les espaces du patch :

```bash
ruff check miniscan/http_custom/raw.py miniscan/http_custom/client.py tests/test_http.py
git diff --check
```

Ruff a répondu `All checks passed!`; `git diff --check` n'a signalé aucun
problème.

## H. Modifications réalisées pendant la séance

1. `miniscan/http_custom/raw.py` : remplacement du squelette incomplet par la requête
   HEAD socket, la lecture en boucle, le décodage et des gardes sur les champs
   de requête ; ajout d'une démonstration exécutable par module.
2. `miniscan/http_custom/client.py` : ajout de la sonde `requests`, de la sélection
   d'en-têtes, de résultats d'erreur explicites, de `get_status` et de
   l'extraction des SAN DNS avec SNI.
3. `tests/test_http.py` : ajout de tests unitaires sans réseau et d'un test
   d'intégration activable pour le labo.
4. `RESUME-HTTP-2026-10-06.md` : synthèse des notions, des résultats et des
   fichiers concernés.
5. `RESUME-HTTP-COMMANDES-2026-10-06.md` : ce journal des manipulations et
   commandes détaillées.

Pour quitter le conteneur puis arrêter le réseau du labo, exécuter :

```bash
exit
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml down
```
