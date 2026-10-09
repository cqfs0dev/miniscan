# Résumé HTTP — 6 octobre 2026

## Objectif de la séance

Mettre en pratique HTTP et TLS dans le réseau isolé du labo, puis compléter la
brique `miniscan/http_custom/` avec :

1. une requête `HEAD` HTTP/1.0 envoyée directement sur une socket TCP ;
2. un client HTTP utilisant `requests`, qui conserve les redirections visibles
   et ne remonte que les en-têtes utiles ;
3. une fonction qui renvoie le statut HTTP ;
4. l'extraction des noms DNS du SAN d'un certificat TLS ;
5. des tests unitaires reproductibles et un test d'intégration facultatif sur
   le service `web` du labo.

Le détail des commandes, de leur ordre et des résultats constatés est dans
[RESUME-HTTP-COMMANDES-2026-10-06.md](./RESUME-HTTP-COMMANDES-2026-10-06.md).

## Notions HTTP retenues

Une requête HTTP comprend une ligne de requête (méthode, chemin, version), des
en-têtes, une ligne vide et, selon la méthode, un corps. La réponse commence
par une ligne de statut, puis des en-têtes, une ligne vide et éventuellement un
corps.

- `GET` récupère une ressource ; `HEAD` demande ses métadonnées sans le corps ;
  `OPTIONS` demande les méthodes permises par le serveur.
- Les statuts `2xx` indiquent un succès, `3xx` une redirection, `4xx` un
  problème de requête/d'accès et `5xx` un problème serveur.
- `403` signifie qu'une ressource est interdite ; `404` indique qu'elle n'a
  pas été trouvée. Distinguer ces résultats est utile lors de la découverte de
  contenu.
- `Server`, `X-Powered-By`, `Content-Type`, `Location` et `Set-Cookie` sont
  des en-têtes de réponse intéressants pour identifier un serveur, un
  framework, un type de contenu, une redirection ou des indices de session.
- Le serveur du labo sert `X-Powered-By: Labo-CMS/1.3`, configuré dans la
  configuration Nginx du service.
- Le virtual hosting permet à une même adresse IP de servir plusieurs sites.
  En HTTP, le serveur sélectionne le site en fonction de `Host`.

## Notions TLS retenues

HTTPS transporte HTTP dans une connexion TLS. TLS fournit le chiffrement,
l'intégrité et l'authentification du serveur. Pendant la négociation TLS, SNI
(*Server Name Indication*) annonce le nom d'hôte que le client demande. Le
certificat est public ; son extension SAN (*Subject Alternative Name*) peut
énumérer les noms DNS couverts.

Dans le labo, `web` utilise HTTP simple. La fonction `get_certificate_sans`
utilise le contexte TLS système vérifiant le certificat, transmet le nom de
l'hôte en SNI et renvoie uniquement les SAN de type DNS. L'inspection réelle
d'un certificat public est décrite dans le guide de commandes ; elle nécessite
un accès réseau HTTPS depuis le conteneur.

## Modifications du code

### `miniscan/http_custom/raw.py`

- Construit une requête `HEAD <chemin> HTTP/1.0` avec l'en-tête `Host`.
- Envoie les octets sur une socket TCP et lit la réponse par morceaux jusqu'à
  fermeture par le serveur.
- Décode la réponse brute en ISO-8859-1, encodage adapté aux octets des
  en-têtes HTTP.
- Vérifie que le chemin commence par `/` et que le chemin et le nom d'hôte ne
  contiennent pas de retours ligne.
- `python -m miniscan.http_custom.raw` lance la démonstration sur `web`.

### `miniscan/http_custom/client.py`

- `probe_http(url, method="HEAD", timeout=5.0)` effectue une requête identifiable
  avec `User-Agent: miniscan/0.1 (labo pedagogique)`.
- `allow_redirects=False` empêche de suivre silencieusement une redirection ;
  son statut `3xx` et son en-tête `Location` restent visibles.
- Le résultat comprend `status`, `headers` (seulement les en-têtes retenus) et
  `final_url` (l'URL demandée). En cas de timeout ou d'erreur de connexion, le
  statut est `None` et le dictionnaire contient aussi `error`.
- `get_status(url)` renvoie le statut de la sonde `HEAD`, ou `None` si la sonde
  signale une erreur réseau.
- `get_certificate_sans(url)` vérifie le certificat TLS et renvoie ses SAN DNS.
  L'URL doit être en HTTPS ; les erreurs de connexion/certificat sont
  propagées explicitement.
- `python -m miniscan.http_custom.client` affiche la sonde structurée de `http://web/`.

### `tests/test_http.py`

Les tests unitaires simulent les réponses HTTP, les sockets et le certificat.
Ils valident la sélection des en-têtes, l'absence de suivi des redirections,
les erreurs réseau, la fonction de statut, la lecture socket, la validation
du chemin et l'extraction des SAN. Ils ne dépendent donc pas de l'Internet.

Le test du labo est activé uniquement avec `MINISCAN_HTTP_URL`. Il vérifie que
la page d'accueil renvoie `200` avec `Server`, que `/admin/` renvoie `200` et
que `/inexistant` renvoie `404`.

## Résultats observés dans le labo

Lors de la vérification du 6 octobre 2026 :

| Requête | Résultat |
|---|---|
| `HEAD http://web/` en socket brute | `HTTP/1.1 200 OK`, `Server: nginx/1.27.5`, `Content-Type: text/html`, `X-Powered-By: Labo-CMS/1.3` |
| `probe_http("http://web/")` | statut `200`, en-têtes `Server`, `Content-Type`, `X-Powered-By` |
| `HEAD /` | `200` |
| `HEAD /admin/` | `200` |
| `HEAD /inexistant` | `404` |
| `OPTIONS /` | `405 Not Allowed` ; aucune réponse `Allow` n'a été observée |
| `GET /` avec `Host: autresite.labo` | même page d'accueil de labo servie par la configuration par défaut |

La requête `OPTIONS` n'a pas produit l'en-tête `Allow` attendu d'une réponse
positive : ce Nginx de labo répond `405`. L'exemple de virtual host confirme
que l'en-tête `Host` est transmis, mais aucune configuration de second site
n'est définie ici ; la page par défaut reste donc affichée.

## Validation automatisée

Dans le conteneur, `python -m pytest -q tests/test_http.py` donne **8 tests
passés et 1 test d'intégration ignoré** par défaut. Avec
`MINISCAN_HTTP_URL=http://web/`, les **9 tests passent**, labo compris.

La vérification Ruff des deux modules HTTP et du fichier de tests passe
également.

## Fichiers concernés

- Modifiés : `miniscan/http_custom/raw.py`, `miniscan/http_custom/client.py`.
- Ajoutés : `tests/test_http.py`,
  `RESUME-HTTP-2026-10-06.md`,
  `RESUME-HTTP-COMMANDES-2026-10-06.md`.
- Les autres changements locaux déjà présents dans le dépôt n'ont pas été
  modifiés dans le cadre de cette séance.
