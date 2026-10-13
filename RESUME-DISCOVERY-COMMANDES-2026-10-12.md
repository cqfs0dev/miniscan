# Découverte d'hôtes — commandes et manipulations — 12 octobre 2026

Ce guide suit le TP du module 08. Les sondes décrites ici génèrent du trafic
actif ; elles sont exécutées uniquement dans le réseau Docker privé du labo.
Ne pas appliquer le balayage à un réseau réel sans autorisation explicite.

## 1. Démarrer le réseau de labo

Depuis WSL, à la racine du dépôt :

```bash
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml up -d --build
docker compose -f labo/docker-compose.yml ps
docker compose -f labo/docker-compose.yml exec scanner bash
cd /work
```

Le réseau est configuré en `172.28.0.0/24`. Les services statiques du labo sont
`scanner` (`172.28.0.5`), DNS (`172.28.0.10`), `web` (`172.28.0.20`),
`web2` (`172.28.0.21`), `cache` (`172.28.0.30`) et `db` (`172.28.0.40`).

## 2. Ping ICMP fourni par le TP

```bash
ping -c 2 web
ping -c 2 db
```

Une réponse ICMP echo confirme la présence et la joignabilité à ce moment-là.
L'absence de réponse ne prouve pas l'absence de la machine : l'ICMP peut être
filtré. C'est pourquoi l'exercice complète ICMP avec un TCP ping.

## 3. Vérifier le sous-réseau et nmap

Afficher les interfaces du conteneur :

```bash
ip -brief addr
```

Dans l'environnement actuel, on s'attend à voir l'interface du scanner dans
`172.28.0.0/24`. L'option `-sn` demande à nmap de faire la découverte sans
scanner les ports :

```bash
nmap -sn 172.28.0.0/24
```

La liste peut varier selon le démarrage des services. Comparer les IP de la
sortie avec la table des services du labo. Sur un segment Ethernet local,
nmap peut utiliser ARP ; dans d'autres cas il peut envoyer des sondes ICMP/TCP.
La méthode rapportée dépend des privilèges et de l'environnement.

Pour exécuter la commande sans découverte préalable, uniquement sur une cible
connue du labo :

```bash
nmap -Pn -p 80 web
```

`-Pn` traite la cible comme active sans effectuer la phase de découverte, puis
effectue tout de même le scan de port demandé. Cela peut éviter de manquer un
hôte connu dont les sondes de découverte sont filtrées, mais augmente le
trafic si utilisé sur une grande plage.

## 4. Tester un TCP ping manuellement

`nc -z` vérifie si une connexion TCP peut être établie sans transmettre de
données applicatives :

```bash
nc -z -v -w 2 web 80
nc -z -v -w 2 db 5432
```

Une connexion acceptée est un signe de présence. Un refus immédiat (RST) est
également un signe de présence : une pile TCP a reçu la demande et a répondu
« aucun service n'écoute sur ce port ». Le silence ou un timeout reste ambigu
et peut venir d'un pare-feu ou d'une perte réseau.

Le conteneur inclut `netcat-openbsd`, qui fournit `nc` mais pas le binaire
`ncat`. `nc -z` est l'équivalent utilisé dans ce TP.

## 5. Lancer `miniscan` sur les hôtes du labo

La sonde `probe_tcp` utilise la connexion TCP standard, sans fabriquer de
paquets bruts ni demander de privilèges élevés. `is_host_up` teste par défaut
les ports témoins 80, 443 et 22 et considère `OPEN` ou `CLOSED` comme preuve de
vie. Si toutes les tentatives expirent ou sont filtrées, elle renvoie `False`,
ce qui signifie « aucune preuve reçue », et non « hôte certainement éteint ».

Lancer le module de démonstration :

```bash
python -m miniscan.discovery.hosts
```

Il développe `web` et `db` via le résolveur DNS du projet puis filtre les
cibles qui répondent.

Forcer une liste de cibles connue, analogue à `-Pn` :

```bash
python -c 'from miniscan.discovery.hosts import discover; print(discover(["web", "web2", "cache", "db"], force=True))'
```

`force=True` ne transmet aucune sonde et retourne toutes les cibles fournies.
Ce mode sert à passer outre le préfiltrage quand les cibles sont déjà connues
et autorisées mais filtrent les sondes ; un scan de ports ultérieur produira
toujours son propre trafic actif.

## 6. Découvrir des hôtes dans une petite plage

`expand_targets` garde son plafond de 1 024 adresses utiles. Le `/28` suivant
ne développe que 14 hôtes IPv4 :

```bash
python -c 'from miniscan.discovery.hosts import discover; from net.targets import expand_targets; print(discover(expand_targets("172.28.0.0/28"), timeout=0.25))'
```

Le `/28` couvre `172.28.0.0` à `172.28.0.15` ; dans le labo, il inclut
notamment le scanner en `172.28.0.5` et le DNS en `172.28.0.10`, mais pas `web`
(`172.28.0.20`). Pour voir également les conteneurs `web` et `web2`, utiliser
une plage labo toujours modeste, le `/27` :

```bash
python -c 'from miniscan.discovery.hosts import discover; from net.targets import expand_targets; print(discover(expand_targets("172.28.0.0/27"), timeout=0.25))'
```

Le `/27` couvre les adresses `.0` à `.31` et reste bien en dessous de la limite
du module targets. La découverte séquentielle attend jusqu'à `timeout` par
port et par hôte silencieux ; choisir un délai court uniquement pour ce petit
réseau de test.

## 7. Tests

Les tests unitaires simulent les réponses TCP ; ils n'envoient pas de sondes :

```bash
python -m pytest -q tests/test_discovery.py
ruff check net/tcp.py miniscan/discovery/hosts.py tests/test_discovery.py
git diff --check
```

Le test vivant du labo est ignoré par défaut. Avec les conteneurs actifs,
l'activer explicitement :

```bash
MINISCAN_DISCOVERY_LIVE=1 python -m pytest -q tests/test_discovery.py
```

Il vérifie que `web` répond, que l'adresse libre `172.28.0.250` ne répond pas
sur le port 80 et que `web`, `web2`, `cache`, `db` sont détectés. Ce test est
actif et doit rester dans le conteneur du labo.

## 8. Arrêter le labo

Quitter le shell du conteneur, puis arrêter les services depuis WSL :

```bash
exit
cd ~/offscan-internship-project/miniscan
docker compose -f labo/docker-compose.yml down
```

## Modifications de la séance

- `net/tcp.py` : états `OPEN`, `CLOSED`, `FILTERED` (et `OPEN_FILTERED` pour
  compatibilité avec la sonde UDP existante) et sonde TCP par
  `socket.create_connection`.
- `miniscan/discovery/hosts.py` : détection séquentielle, ports témoins par
  défaut, sémantique prudente de `False` et option `force=True`.
- `tests/test_discovery.py` : cas simulés, garde-fou CIDR et test labo opt-in.
- `JOURNAL.md` et `README.md` : ajout d'un lien vers cette séance.
- `RESUME-DISCOVERY-2026-10-12.md` et ce fichier : résumé et commandes.
