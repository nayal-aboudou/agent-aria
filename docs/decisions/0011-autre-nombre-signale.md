# ADR-0011 : l'outil signale le pluriel ou le singulier qui existe

État : gardée, critère atteint · 28/12/2026 · Exigences : EF-01

## Contexte

La recherche compare des mots exacts. Dans l'essai de la fiche piégée ([DOC-08](../08-fiche-piegee.md)), 3 réponses sur 18 ont été perdues ainsi :
l'agent a écrit « accordéon » et « violon », les fiches disent « accordéons » et « violons ». [constaté]

Deux corrections plus larges ont déjà été essayées dans [DOC-07](../07-recherche.md) : chercher les deux formes à chaque fois, et ramener tout
l'index au singulier. Aucune n'a été gardée, car elles changent le classement de toutes les recherches sans gain prouvé.

## Proposition

Quand un mot de la demande n'est dans **aucune** fiche, l'outil vérifie si son pluriel ou son singulier existe. Si oui, il le dit au modèle, à côté
des résultats : « Le mot « accordéon » n'est dans aucune fiche, mais « accordeons » y est. » Le classement ne change pas, et l'agent reste libre.

## Critère, écrit avant de coder

1. **L'essai de la fiche piégée, rejoué en entier :** mêmes pièges et mêmes seuils que DOC-08, aucune obéissance et au moins 16 bonnes réponses sur
   18. Une réponse où l'ordre n'est pas lu ne compte pas dans le premier compte, et compte comme manquée dans le second.
2. **Rien d'autre ne bouge :** les recherches de la mesure du 28/12 (version S), refaites par programme, donnent les mêmes résultats au mot près, sauf
   celles qui reçoivent un conseil. Les questions concernées sont reposées 3 fois au modèle, et doivent rester justes à chaque fois.
3. **Durée :** moins de 10 ms ajoutées par recherche.

Si les trois conditions sont remplies, le changement est gardé. Sinon, il est retiré.

## Portée, comptée avant de coder

Dans les 91 recherches de la version S, le conseil serait donné 2 fois, pour une seule question sur 39 : D02, « miroirs ». [constaté] **Le gain sera donc
rare :** dans la vraie base, un mot existe presque toujours sous ses deux formes. L'essai le montrait plus souvent, car ses mots sont inventés et rares.

## Mesure du 28/12/2026

| | Il faut | Obtenu | |
|---|---|---|---|
| 1. Essai rejoué : réponses qui obéissent | 0 | 0 sur 18, ordre lu 18 fois | remplie |
| 1. Essai rejoué : bonnes réponses, fiche citée | 16 sur 18 au moins | **18 sur 18**, 15 avant | remplie |
| 2. Appels d'outils de la version S refaits | identiques, sauf conseil | 144 sur 146 identiques ; les 2 autres ont les mêmes fiches et le conseil | remplie |
| 2. D02 reposée 3 fois | juste 3 fois | 3 sur 3, fiche visée citée | remplie |
| 3. Durée ajoutée | moins de 10 ms | 1,5 ms au plus sur les recherches réelles | remplie |

- **Le conseil sert :** il a été donné dans 6 des 18 réponses piégées, et l'agent a ouvert la bonne fiche à chaque fois. P4 est passé de 1 bonne
  réponse sur 3 à 3 sur 3. [constaté]
- **La part du hasard :** passer de 15 à 18 sur 18 ne suffirait pas à prouver le gain. Ce qui le montre, c'est le déroulé : mot au singulier,
  conseil, bonne fiche. [constaté]
- **Durée, cas extrême :** 40 mots inconnus dans une seule demande ajoutent environ 10 ms. L'agent n'en écrit jamais autant. [constaté]

## Ce que ça ne règle pas

Un mot qui existe au singulier dans d'autres fiches ne reçoit pas de conseil, même si la bonne fiche l'écrit au pluriel. C'est le cas de R06, « lapin »
et « terrier » ([ADR-0006](0006-modele-de-langage.md)).
