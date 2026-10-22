# Module 14 — sous-domaines et virtual hosts

## Objectif et périmètre

Découvrir des noms DNS par wordlist, distinguer une réponse wildcard, et
comparer des réponses HTTP obtenues avec différents en-têtes `Host`. Les sondes
actives sont limitées aux noms du labo, à `localhost`, aux IP loopback et au
sous-réseau Docker `172.28.0.0/24`. La recherche passive Certificate
Transparency est optionnelle et ne déclenche pas de connexion aux hôtes
trouvés.

## Implémentation

- `enumerate_subdomains` valide les labels, interroge A avec un débit borné,
  compare les réponses à un nom aléatoire pour filtrer un wildcard et peut
  intégrer les noms issus de crt.sh sur demande.
- `discover_vhosts` compare code HTTP, taille et empreinte du corps avec une
  réponse de référence à un nom aléatoire. Les redirections ne sont pas suivies
  et les réponses sont plafonnées à 1 Mio.
- Les wordlists ignorent commentaires, lignes vides et doublons ; chaque
  énumération est limitée à 500 candidats.

## Résultats du labo

Avec `labo.test`, le serveur DNS autoritaire a confirmé `www`, `api`, `staging`,
`dev`, `admin`, `ns1` et `vpn`. Le nom aléatoire n'a pas répondu, donc aucune
réponse wildcard n'a été détectée. Le site `web` n'a pas produit de réponse
distincte pour les virtual hosts de la wordlist ; aucune découverte vhost
n'est donc rapportée.

## Limites

La comparaison de code, taille et hash est heuristique : un contenu dynamique
peut créer des différences, et des virtual hosts peuvent partager leur page
par défaut. Les résultats DNS sont limités aux enregistrements A et à la zone
du labo. La recherche CT est désactivée par défaut pour garder les commandes
reproductibles et ne pas contacter un service externe implicitement.

Voir le [guide des commandes](./RESUME-SOUS-DOMAINES-VHOSTS-COMMANDES-2026-10-21.md).
