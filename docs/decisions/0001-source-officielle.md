# ADR-0001 : utiliser la base officielle du BARPI

État : validée · 26/12/2026 · Exigences : EF-07, ENF-03, ENF-07

## Contexte

Deux copies d'ARIA existent sur data.gouv.fr. La première, faite par un particulier, est figée en octobre 2020 (53 000 fiches). La
seconde est publiée par le BARPI : version du 21/10/2026, plus de 60 000 fiches, un CSV de 86,9 Mo.

## Décision

Prendre la version officielle du 21/10/2026, et garder son empreinte SHA-256.

## Options écartées

- **Copie de 2020** : licence plus libre, mais non officielle et vieille de six ans.
- **Export du site ARIA** : limité à 500 résultats, avec identification.

## Conséquences

- Usage non commercial seulement, avec le BARPI cité.
- Le dépôt contient le script de téléchargement, jamais les données.
- Le fichier semble mal formé par endroits : l'étape 1 doit le mesurer.

## À revoir si

Une nouvelle version sort pendant le projet. On garde alors celle du 21/10 jusqu'à la fin de l'examen, pour que les chiffres restent
comparables.
