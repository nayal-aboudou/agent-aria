# ADR-0006 : choix du modèle de langage

État : ouverte, à trancher à l'étape 5 · 26/12/2026 · Exigences : EF-06, EF-08, ENF-05, ENF-08

## Contexte

Aucune étape avant la cinquième n'a besoin du modèle. L'architecture l'isole dans le composant C6, donc ce choix peut attendre sans
bloquer.

## Options

| Option | Pour | Contre |
|---|---|---|
| Modèle en ligne haut de gamme | meilleur choix des outils | le plus cher |
| Modèle en ligne économique | presque gratuit pour 45 questions | qualité à mesurer |
| Petit modèle sur le PC | gratuit, hors ligne | carte graphique de 2 Go, donc lent et limité |

Ordre de grandeur **supposé**, pour 20 000 tokens lus et 2 000 écrits par question :

| Modèle (prix relevés le 10/12/2026) | Par question | Pour 45 questions |
|---|---|---|
| Claude Opus 5.6 (4 $ et 20 $ par million) | 0,12 $ | 5,40 $ |
| Claude Sonnet 5.6 (2 $ et 10 $ par million) | 0,06 $ | 2,70 $ |
| Claude Haiku 5.5 (0,10 $ et 0,50 $ par million) | 0,003 $ | 0,14 $ |

## Comment on tranchera

Trois questions de réglage sur deux modèles au moins, coût et réponses notés. On garde le moins cher qui atteint les objectifs.

## Règle à respecter

Les réponses attendues sont écrites et vérifiées par Nayal, pas par un modèle. Sinon, l'examen mesurerait la ressemblance avec ce modèle.
