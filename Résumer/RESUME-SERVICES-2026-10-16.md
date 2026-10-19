# Module 11 — détection de services et bannières

**Date : 16 octobre 2026**
**Périmètre :** identification en lecture seule des services du labo Docker.

## Objectifs et réalisation

Un port ouvert ne révèle pas quel logiciel écoute. Le numéro de port n'est
qu'une convention ; l'identification s'appuie sur la réponse du service.
`miniscan.services.detect` fournit :

- `grab_banner` : lit une bannière spontanée puis, si besoin, envoie une sonde
  en lecture et lit la réponse.
- `identify` : rapproche la bannière des signatures simples SSH, Redis et
  FTP/SMTP ; reconnaît Redis sur 6379 avec `INFO server`.
- Pour les ports HTTP courants, envoie une requête `HEAD` au moyen du client
  HTTP existant et interprète `Server`, `X-Powered-By` et `Set-Cookie`.
- Retourne les champs `service`, `version`, `banner` et `source`. Une réponse
  sans signature est rendue comme `unknown`; une erreur HTTP est signalée
  explicitement.

Les sondes Redis n'utilisent que `INFO server`, qui lit l'information du
serveur. Aucun ordre d'écriture ou de modification n'est envoyé.

Les résultats peuvent être associés au scanner :

```python
result = scan_host("web", ports=(80, 443), identify_open_ports=True)
print(result.ports)
print(result.services)
```

`ScanResult.identify_services()` n'interroge que les ports marqués `OPEN`.
L'intégration est désactivée par défaut dans `scan_host` afin qu'un scan
ordinaire n'ajoute pas de nouvelles requêtes de fingerprinting sans choix
explicite.

## Validation automatisée

Les tests simulés couvrent les bannières, les timeouts, les signatures, les
en-têtes HTTP, l'erreur HTTP, le filtrage des ports non ouverts et le branchement
dans `ScanResult`. Ils ne contactent pas le réseau.

Le test d'intégration live est opt-in et n'interroge que `web`, `web2` et
`cache` dans le réseau Docker :

```bash
MINISCAN_SERVICES_LIVE=1 python3 -m pytest -q tests/test_services.py
```

Résultats mesurés le 16 octobre dans le labo :

- Tests simulés et intégration live : **14 passed**.
- Ruff : **All checks passed!**
- `web:80` : nginx **1.27.5** via `Server: nginx/1.27.5`.
- `web2:80` : Apache **2.4.68** via `Server: Apache/2.4.68 (Unix)`.
- `cache:6379` : Redis **7.4.11** via la sonde `INFO server`.
- `db:5432` : PostgreSQL identifié par Nmap comme **9.6.0 ou ultérieur**.
- Nmap `-sV` a reconnu les mêmes identités sur les trois premiers services et
  identifié PostgreSQL sur le port 5432.
- `python3 -m miniscan.scan.scanner` a affiché `web:80 open (nginx 1.27.5)`;
  les ports 22, 81, 443 et 8080 étaient fermés à cette exécution.

Les versions et en-têtes peuvent varier avec les images. Ces observations
décrivent cette exécution du labo uniquement.

## Limites et sécurité

- Reconnaissance en lecture seule uniquement ; une version trouvée n'autorise
  pas une exploitation.
- Les signatures sont volontairement limitées et ne remplacent pas la base
  étendue de sondes et de correspondances de `nmap -sV`.
- Les ports HTTP sont sélectionnés par liste courante. Les services du labo
  restent la référence de cet exercice.
- Une valeur de `Server` est une déclaration du serveur, pas une preuve
  cryptographique de son implémentation.

Voir le [guide des commandes](./RESUME-SERVICES-COMMANDES-2026-10-16.md) pour
la démo dans le labo.
