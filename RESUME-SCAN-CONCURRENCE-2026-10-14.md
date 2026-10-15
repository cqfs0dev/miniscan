# Module 10 — concurrence, débit et performance

**Date : 14 octobre 2026**
**Périmètre :** comparaison des modes TCP séquentiel, threads et asyncio, dans
le réseau Docker isolé du labo.

## Pourquoi concurrencer les scans ?

Une sonde TCP passe l'essentiel de son temps à attendre une connexion ou son
timeout : elle est **I/O-bound**. En séquentiel, ces attentes s'additionnent.
Les threads partagent le travail en parallèle et sont utiles pour l'I/O car
Python relâche le GIL pendant l'attente réseau. `asyncio` peut gérer de
nombreuses connexions sur un seul thread. Une sémaphore borne le nombre de
sondes concurrentes.

Ces modèles n'autorisent pas un débit illimité. `miniscan` applique par défaut
un plafond commun de **100 sondes démarrées par seconde** aux trois modes. Le
plafond vise un comportement mesuré et réduit le bruit ; il s'ajoute à la borne
de concurrence (`50` workers threadés, `100` tâches asyncio par défaut). Les
valeurs sont configurables pour les essais autorisés du labo.

## Fonctionnalités

- `scan_host(..., mode="sequential")` conserve le mode simple et séquentiel.
- `mode="threaded"` utilise `ThreadPoolExecutor`, plafonné par `max_workers`.
- `mode="async"` utilise asyncio, plafonné par `concurrency`.
- Le paramètre `rate` règle le débit maximal de départ des sondes, en
  opérations par seconde ; une valeur positive est obligatoire.
- `retries=1` relance une fois les sondes `FILTERED` uniquement. Les états
  `OPEN` et `CLOSED` ne sont pas réessayés.
- Les erreurs de sonde en mode threadé sont remontées avec l'hôte et le port,
  sans les convertir silencieusement en résultat réseau.
- Le benchmark compare les pools threadés de 50, 200 et 1 000 workers par
  défaut, puis vérifie que chaque configuration retourne la même carte d'états
  que le mode séquentiel.

Exemple :

```python
from miniscan.scan.scanner import scan_host

result = scan_host(
    "web",
    ports="1-1000",
    mode="threaded",
    max_workers=50,
    rate=100,
    retries=1,
)
print(result.open_ports())
```

## Résultats mesurés

Les tests unitaires sont simulés ; ils ne génèrent pas de connexions. Le
benchmark et les commandes nmap sont des essais actifs, exécutés uniquement
sur `web` du réseau isolé. Résultats observés sur 1 000 ports, avec plafond de
100 sondes/s et une exécution par mode :

| Mode | Durée | Ports ouverts |
|---|---:|---:|
| séquentiel | 10,13 s | 1 |
| threads, 50 workers | 10,15 s | 1 |
| threads, 200 workers | 10,16 s | 1 |
| threads, 1 000 workers | 10,28 s | 1 |
| asyncio, 100 tâches max. | 11,67 s | 1 |

Les états étaient identiques ; `80/tcp` était ouvert. Pour nmap, `-T2` a
également trouvé `80/tcp` ouvert en **400,73 s** (temps `time` : 6 min 40,959
s) ; `-T4` l'a trouvé en **0,24 s** (temps `time` : 0,337 s). Ces chiffres sont
des mesures d'une seule exécution dans ce labo, et non des performances
généralisables.

Le benchmark complet par défaut refait cinq passages (séquentiel, trois
tailles de pool, asyncio) et dure environ une minute sur cette plage.

Un rate limit commun borne naturellement les modes concurrents : si les sondes
répondent toutes plus vite que la cadence fixée, leurs durées peuvent être
proches. L'essai observé n'a donc pas montré d'accélération ; asyncio a même
été un peu plus lent que les autres sur ces ports majoritairement fermés.
Sur des ports qui expirent, la concurrence peut recouvrir les attentes, mais
les résultats dépendent des timeouts, du débit, du réseau et de l'état des
ports. Comparer également la justesse des états, pas seulement la durée.

## Rate limiting et réessais

Le rate limiter sérialise les départs des sondes avec un intervalle minimal de
`1 / rate`. Le mode asyncio utilise le même principe avec un verrou asynchrone ;
la sémaphore borne en plus les tâches actives. Le délai et le débit ne sont pas
des mécanismes d'autorisation : ils ne légitiment jamais le scan d'une cible
hors périmètre.

Une réponse `FILTERED` peut signifier perte, filtrage ou timeout. Un seul
réessai améliore la robustesse sans multiplier sans fin les requêtes. Une
sonde encore `FILTERED` après le nombre d'essais configuré garde cet état.

## Limites et sécurité

- N'utiliser que des hôtes explicitement autorisés ; les exemples sont
  configurés pour le service `web` du labo.
- Ne pas augmenter workers, concurrence ou débit « pour voir » sur un service.
- L'approche reste TCP connect via la pile système, avec état par port ; ce
  n'est pas l'approche stateless à paquets forgés de masscan.
- Masscan requiert des privilèges de paquets bruts et un débit très prudent.
  Cette séance ne demande pas de l'exécuter.

Voir [le guide des commandes](./RESUME-SCAN-CONCURRENCE-COMMANDES-2026-10-14.md)
pour lancer les tests et mesurer les outils dans le labo.
