# ADR-0002 : SQLite et sa recherche plein texte

État : validée · 26/12/2026 · Exigences : EF-01, EF-03, ENF-03, ENF-04, ENF-06

## Contexte

Environ 60 000 fiches, un seul utilisateur, une base écrite une fois puis seulement lue. Il faut chercher dans du texte français et
compter par critère.

## Décision

SQLite avec le module FTS5, classement BM25, accents ignorés. Vérifié sur le PC : SQLite 3.50.4, FTS5 présent.

## Options écartées

| Option | Pour | Contre ici |
|---|---|---|
| PostgreSQL | recherche en français intégrée, plusieurs utilisateurs | un serveur à installer pour chaque personne qui teste |
| Elasticsearch | très bon moteur de recherche | lourd pour 60 000 fiches |
| Base de vecteurs seule | trouve les synonymes | ne sait pas compter, résultats plus durs à expliquer |

## Conséquences

- Un seul fichier, ouvert en lecture seule par l'agent.
- FTS5 ne connaît pas les pluriels ni les conjugaisons du français : la perte sera mesurée à l'étape 3.
- La recherche par le sens reste possible ensuite, si les échecs mesurés la justifient.

## À revoir si

La recherche dépasse 200 ms, ou si trop de bonnes fiches sont manquées sur les 15 questions de réglage.
