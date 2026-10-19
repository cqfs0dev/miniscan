# Résumé — Fingerprinting web (module 12)

## Objectif

Identifier les technologies visibles d'un service web à partir de signaux
publics, sans tester de vulnérabilités ni explorer de chemins sensibles.

## Travail réalisé

- `miniscan.web.fingerprint.fingerprint` regroupe les indices provenant des
  en-têtes HTTP, cookies, balises meta generator et chemins d'actifs HTML.
- `favicon_hash` applique le MurmurHash3 signé à l'encodage Base64 du favicon,
  selon la convention Shodan. Un favicon absent ou inaccessible est signalé
  par `None`.
- La réponse distingue `technos`, `generator`, `favicon` et `cdn`; les indices
  Cloudflare, Fastly, Amazon CloudFront et proxy générique sont reconnus.
- `ScanResult.fingerprint_web_services()` enrichit uniquement les ports web
  ouverts déjà identifiés. `scan_host(..., fingerprint_web=True)` active
  explicitement l'identification de services puis leur fingerprinting.
- `miniscan/web/favicon_signatures.json` contient trois entrées artificielles
  reproductibles pour les tests. Elles sont explicitement étiquetées comme
  fixtures et ne constituent pas une base de signatures favicon réelles.

## Résultat observé dans le labo

Le site `web` annonce `Server: nginx/1.27.5` et
`X-Powered-By: Labo-CMS/1.3`. Le fingerprint reconnaît nginx ; il ne prétend
pas identifier PHP, car l'en-tête ne le suggère pas. Le serveur `web2` est
identifié comme Apache httpd. Aucun favicon personnalisé ni CDN/WAF n'a été
confirmé sur ces deux services.

## Validation

Les tests mockés couvrent les signatures HTTP, cookies, HTML, CDN, hash
favicon, correspondance du mini-catalogue et intégration au résultat du scan.
Les résultats de tests et commandes reproductibles sont consignés dans le
[guide des commandes](./RESUME-WEB-FINGERPRINT-COMMANDES-2026-10-19.md).

## Limites

Les signatures sont volontairement réduites ; une absence d'indice ne prouve
pas l'absence d'une technologie. Le catalogue favicon local est destiné à
l'apprentissage et ne doit pas être interprété comme une base réelle.
L'identification reste une observation : aucun contournement de CDN/WAF ni
test de vulnérabilité n'est effectué.
