# ADR-0005 : vérifier les citations par programme

État : validée · 26/12/2026 · Exigences : EF-04, EF-05, ENF-01

## Contexte

Un modèle peut inventer un numéro ARIA crédible, ou citer de mémoire un vrai accident jamais consulté. Dans un sujet de sécurité, une
fausse source est pire qu'une absence de réponse.

## Décision

Avant d'afficher la réponse, un programme contrôle que chaque numéro cité a été renvoyé par un outil pendant cette question. Sinon,
une seule correction est demandée, puis la réponse est bloquée.

## Options écartées

- **Le demander dans la consigne** : nécessaire, mais pas suffisant, car rien ne le garantit.
- **Un second modèle comme juge** : utile pour juger le sens, mais plus cher et faillible.

## Conséquences

- L'objectif de 100 % devient une règle du système, plus une espérance.
- Le contrôle ne prouve pas que la fiche dit bien ce que la réponse affirme. L'examen final le vérifie à la main.

## À revoir si

L'examen montre des citations valides mais mal utilisées.
