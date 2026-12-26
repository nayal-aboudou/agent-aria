# ADR-0004 : des outils aux paramètres contrôlés, pas de SQL libre

État : validée · 26/12/2026 · Exigences : EF-01, EF-02, EF-03, ENF-06

## Contexte

Le modèle pourrait écrire lui-même des requêtes SQL. Ce serait souple, mais on ne saurait plus ce qui peut s'exécuter.

## Décision

Trois outils seulement : `chercher_accidents`, `lire_fiche` et `compter`. Les paramètres sont typés, les regroupements viennent d'une
liste fermée, et la base est ouverte en lecture seule.

## Options écartées

- **SQL écrit par le modèle** : plus de questions possibles, mais des erreurs discrètes, comme un comptage faux qui a l'air juste.
- **Un outil unique « chercher »** : plus simple, mais incapable de compter correctement.

## Conséquences

- Chaque outil se teste sans modèle.
- Certaines questions chiffrées resteront hors de portée. L'agent devra le dire.

## À revoir si

Plusieurs questions de réglage échouent parce qu'aucun outil ne permet d'y répondre.
