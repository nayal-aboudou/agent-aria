# ADR-0008 : la réponse annonce son statut

État : proposée · 26/12/2026 · Exigences : EF-04, EF-05, ENF-01

## Contexte

ADR-0005 bloque les fiches citées sans avoir été consultées. Il reste une question : comment un programme sait-il qu'une réponse **sans aucune
citation** est normale ? Un refus ou un comptage n'a pas de fiche à citer, un récit d'accident doit en avoir une.

## Proposition

La première ligne de la réponse est un statut, retiré avant l'affichage. Chaque statut a sa condition, contrôlée par programme.

| Statut | Condition |
|---|---|
| `SOURCES` | au moins une fiche citée, et toutes consultées pendant cette question |
| `COMPTAGE` | l'outil `compter` a réussi pendant cette question |
| `REFUS` | aucune : le texte du modèle n'est pas affiché, le programme écrit le sien ([ADR-0010](0010-refus-ecrit-par-le-programme.md)) |

Un nombre à cinq chiffres absent des résultats d'outils est refusé aussi. Sinon, un faux numéro écrit sans le mot « ARIA » passerait.

## Options écartées

- **Deviner le statut avec des mots comme « je ne trouve pas »** : fragile, une tournure imprévue suffit à tromper le contrôle.
- **Demander toute la réponse en JSON** : plus strict, mais chaque fournisseur le fait à sa façon (ENF-08).

## Conséquences

- L'examen saura compter les refus sans relire chaque réponse.
- Si le modèle oublie le statut, il utilise sa seule correction.

## Ce que ce contrôle ne voit pas

- Un numéro de un à quatre chiffres écrit sans le mot « ARIA ». Environ 15 % des fiches ont un numéro aussi court. [constaté]
- Un nombre d'accidents faux, si `compter` a été appelé mais mal recopié.

## À revoir si

Le vrai modèle oublie souvent le statut sur les questions de réglage.
