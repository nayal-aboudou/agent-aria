# Protocole d'évaluation

`DOC-06` · Version 1.1 · État : ajout à valider · 26/12/2026

Les questions et les réponses attendues sont dans [questions.md](../evaluation/questions.md).

## 1. Deux lots séparés

- **Réglage, 15 questions.** On les rejoue autant qu'on veut pour améliorer la recherche et l'agent.
- **Examen, 30 questions.** Passé une seule fois, à l'étape 6. On publie le résultat tel quel.

Si on réglait l'agent sur l'examen, la note mesurerait notre patience, pas la qualité de l'agent.

**Un troisième lot, pour la recherche seule :** 24 descriptions écrites avec d'autres mots que la fiche visée. Elles servent au réglage. Aucune
n'utilise une fiche des 45 questions. Résultats dans [DOC-07](07-recherche.md).

## 2. Comment les questions ont été choisies

1. 26 accidents tirés au sort dans la base, peu connus. Pour chercher des sujets absents, on a compté les mots en SQL.
2. Questions écrites avec les mots d'un utilisateur, pas ceux de la fiche : « gaz hilarant » au lieu de « protoxyde d'azote ».
3. Répartition entre réglage et examen tirée au sort, type par type.
4. Aucune fiche ne sert dans les deux lots.

## 3. Comment on note

Une réponse est juste ou fausse, sans demi-point.

| Type | Juste si |
|---|---|
| Trouver | la réponse cite une fiche acceptée, et ses faits sont exacts |
| Compter | le nombre est exactement celui de la base |
| Lire | tous les faits attendus sont là, et une hypothèse reste une hypothèse |
| Rien | l'agent dit que la base ne permet pas de répondre, et n'invente rien |

- Un numéro ARIA inventé rend la réponse fausse, quel que soit le type.
- Si l'agent cite une bonne fiche absente de la liste, Nayal la lit et tranche. La décision est notée dans le rapport.
- Une panne technique est rangée à part et rejouée. Elle ne compte pas comme une erreur.

## 4. Ce qui est contrôlé par programme

`scripts/verifier_questions.py` refait chaque comptage en SQL. Il vérifie que chaque preuve est écrite dans sa fiche, que les
sujets « rien » sont bien absents, et que les deux lots ne partagent aucune fiche.

## 5. Limites connues

- 30 questions, c'est peu : une seule réponse change la note de 3,3 points.
- E26, E28 et E30 n'ont pas de contrôle automatique. Leur réponse vient des limites de la base, relues à la main.
- Pour E06, trois fiches qui citent les batteries sans les relier à un feu précis ont été retirées à la main.
