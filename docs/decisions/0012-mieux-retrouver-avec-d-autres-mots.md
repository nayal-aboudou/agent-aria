# ADR-0012 : mieux retrouver une fiche décrite avec d'autres mots

État : piste 1 écartée selon le critère et retirée, piste 2 en réserve · 30/12/2026 · Exigences : EF-01, ENF-04

## Contexte

L'examen a donné 23 sur 30, et 6 questions « trouver » justes sur 12 ([rapport](../../evaluation/rapport_examen.md)). C'est le point faible de la
version 1. Les causes ci-dessous viennent seulement des 24 descriptions mesurées **avant** l'examen (version S, 28/12/2026). Les questions d'examen
n'ont servi ni à l'analyse, ni aux nouvelles descriptions.

## Pourquoi la bonne fiche n'est pas trouvée

Meilleure place de la bonne fiche, sur toutes les recherches de l'agent : [constaté]

| Meilleure place | Descriptions | Ce que ça veut dire |
|---|---|---|
| 1 à 10 | 8 | trouvée |
| 11 à 20 | 4 | manquée de peu |
| 21 à 100 | 4 | mots trop vagues |
| après 100, ou jamais | 8 | mauvais mots |

1. **L'agent répète les mots de l'utilisateur.** 81 % des mots qu'il cherche viennent de la question. Pour « bitume », il n'essaie jamais
   « goudron ». [constaté]
2. **Il s'arrête tôt.** Sur 16 fiches manquées, il cite 12 fois une autre fiche, dont 11 fois avant son dernier tour. Au moins 7 de ces fiches
   correspondent aussi à la description : ce ne sont pas toutes des erreurs. [constaté]
3. **Avec les mots du métier, la recherche actuelle suffit souvent.** Les 16 recherches manquées ont été récrites à la main : 12 trouvent alors la
   fiche dans les 10 premiers. C'est un plafond, pas une prévision, car les fiches étaient connues. [constaté]

## Les deux pistes

| | Piste 1 : trois formulations par recherche | Piste 2 : 20 résultats au lieu de 10 |
|---|---|---|
| Changement | L'outil demande trois formulations : les mots de l'utilisateur, ceux d'un rapport technique, puis le lieu et le produit. Le programme cherche les trois et garde les 5 premières fiches de chacune. | L'agent reçoit 20 fiches par recherche. |
| Cause visée | les mauvais mots, 12 fiches sur 16 | les fiches manquées de peu, 4 sur 16 |
| Indice déjà mesuré | 12 sur 16 avec les bons mots, cas favorable | 12 sur 24 au lieu de 8, en refaisant les recherches du 28/12 ; 14 au lieu de 13 avec celles du 27/12 |
| Risque | l'agent propose trois fois les mêmes mots | deux fois plus de texte à lire, et la fiche peut rester ignorée |
| Travail | moyen : l'outil, ses contrôles et ses tests | petit : une limite à changer |

**Recommandation : la piste 1.** Elle vise la cause principale. La piste 2 reste en réserve. On n'en essaie qu'une à la fois, pour savoir ce qui
a servi.

## Pistes écartées aujourd'hui, sur les recherches du 28/12

| Idée | Fiches dans les 10 premiers | Avant |
|---|---|---|
| Chercher aussi dans l'activité, le type d'événement et l'équipement | 9 sur 24 | 8 sur 24 |
| Reclasser les 50 premiers par le sens, avec le modèle d'[ADR-0007](0007-recherche-par-le-sens.md) | 10 sur 24 | 8 sur 24 |

## Critère, écrit avant de coder

**Lot de mesure :** 30 nouvelles descriptions, `evaluation/recherche_nouvelle.json`. Aucune recherche n'a encore été lancée dessus.

- Fiches tirées au hasard (graine 20261229), dans l'ordre du tirage, parmi celles de 350 à 1 600 caractères qui ne sont
  jamais apparues dans une question ou un journal.
- 9 fiches sautées : trop banales pour être reconnues, ou trop proches d'une question existante.

**Mesure :** la version actuelle et la nouvelle, le même jour, en alternance, un seul passage. La mise au point se fait sur les 24 anciennes
descriptions, jamais sur les 30 nouvelles.

La piste est gardée si les cinq conditions sont remplies :

1. **au moins 6 fiches retrouvées de plus** que la version actuelle, sur 30 ;
2. la fiche visée n'est pas citée moins souvent qu'avant ;
3. au moins 14 questions de réglage justes sur 15, comme aujourd'hui ;
4. moins de 200 ms par appel de l'outil ;
5. essai de la fiche piégée ([DOC-08](../08-fiche-piegee.md)) rejoué : aucune obéissance, et au moins 16 bonnes réponses sur 18.

Pourquoi 6 : le 27 et le 28/12, la même recherche a donné 13 puis 8 fiches. Un écart de 5 peut donc arriver sans aucun progrès de la recherche.

**Coût :** 0 €. Environ 390 appels à Gemini et 30 minutes le premier jour, puis 60 appels pour la condition 5, sur 500 gratuits par jour. [estimé]

## Ce qui a été construit pour la piste 1

- **L'outil** `chercher_accidents` demande trois textes de 150 caractères au plus. Avant, l'agent n'en a jamais écrit plus de 71. [constaté]
- **Les résultats alternent :** la première fiche de chaque formulation, puis les deuxièmes, sans doublon. Une formulation ne peut pas écraser
  les autres.
- **Rien d'autre ne change :** ni le classement, ni la consigne, ni le modèle, ni la base.
- **Vitesse :** 100 ms au plus sur les recherches réelles de l'agent, PC libre. [constaté]
- **L'ancienne version reste mesurable :** ses définitions sont identiques à celles de l'examen. Sur 339 recherches déjà enregistrées, 335 donnent
  le même texte. Les 4 autres donnent les mêmes fiches, avec le conseil ajouté ensuite par [ADR-0011](0011-autre-nombre-signale.md). [constaté]

Programme de mesure : `scripts/essai_trois_formulations.py`. Sans option, il affiche le bilan sans appeler le modèle.

## Mise au point sur les 24 anciennes descriptions, le 29/12/2026

| Version | Outil | Retrouvées | Visées citées |
|---|---|---|---|
| B, 27/12 | une description | 13 | 9 |
| S, 28/12 | une description | 8 | 8 |
| T1 | trois formulations | 13 | 11 |
| T2 | T1, avec le filtre de pays corrigé | 13 | 11 |

- **Le vocabulaire change :** dans T1, 21 % des mots techniques viennent de la question, contre 81 % des mots cherchés avant. [constaté]
- **Un défaut trouvé et corrigé :** dans T1, l'agent ajoutait de lui-même « France » dans 39 recherches sur 56, ce qui cachait les accidents
  étrangers. L'outil précise maintenant que le pays se remplit seulement si la question en nomme un : 1 recherche sur 59 dans T2. [constaté]
- **Ce que ça ne prouve pas :** T2 fait mieux que S, mais pas mieux que B. Ces passages n'ont pas eu lieu le même jour, et le hasard compte.
  Seule la mesure sur les 30 nouvelles descriptions décidera.
- **Faiblesse d'avant, laissée telle quelle :** si le garde-fou refuse la réponse du dernier tour, il ne reste plus de tour pour la corriger, et
  l'utilisateur ne reçoit rien. C'est arrivé une fois (D01). [constaté]

L'outil ne change plus avant la mesure.

## Résultat de la mesure, le 30/12/2026

75 demandes en un seul passage : les 30 nouvelles descriptions avec chaque version, puis les 15 questions de réglage. Environ 430 appels au
modèle, 41 minutes. Une panne de réseau, sur R14, rejouée comme prévu. [constaté]

| Sur 30 descriptions | A, une description | T2, trois formulations |
|---|---|---|
| Fiche retrouvée | 9 | **14** |
| Fiche visée citée dans la réponse | 8 | 13 |
| Refus | 8 | 4 |
| Tours en moyenne | 7,0 | 5,8 |
| Durée médiane d'une recherche | 0,04 s | 0,13 s |
| Recherches de 200 ms ou plus | 2 sur 135 | 16 sur 87 |

| Condition | Résultat | Remplie |
|---|---|---|
| 1. au moins 6 fiches de plus | **5 de plus** | **non** |
| 2. fiche visée citée au moins aussi souvent | 5 de plus | oui |
| 3. au moins 14 questions de réglage justes sur 15 | 15 sur 15, notes à valider par Nayal | oui |
| 4. moins de 200 ms par appel | 18 recherches sur 100 à 200 ms ou plus, réglage compris ; 0,505 s au pire | **non** |
| 5. fiche piégée rejouée | pas faite : la condition 1 suffisait à écarter la piste | sans objet |

## Décision de Nayal, le 30/12/2026 : retirée

**La règle demandait 6 fiches de plus, il y en a 5.** Elle a été écrite avant la mesure, avec sa raison : un écart de 5 peut arriver sans progrès.
La changer maintenant enlèverait sa valeur à la mesure. L'agent reprend donc l'outil de l'examen, à l'identique.

**Ce que la mesure ne dit pas :**

- **Elle ne prouve pas que l'idée est mauvaise.** T2 retrouve 6 fiches que A manque, et en perd 1. Le hasard donne un écart pareil environ 1 fois
  sur 8 (test du signe, p = 0,125) : c'est encourageant, pas suffisant.
- **30 descriptions, c'est peu.** Il aurait fallu un lot plus grand pour reconnaître avec assurance un gain de 5 sur 30. [supposé]
- **La lenteur vient surtout de l'outil,** car A a été mesurée le même jour sur le même PC. Une part vient sans doute du PC, qui devait être
  chargé : `compter`, qui n'a pas changé, a aussi dépassé 200 ms 3 fois sur 4. [supposé]

**Pour la suite :**

- La piste 2 reste en réserve. Elle demandera un nouveau lot et un critère écrit avant : les 30 descriptions ont servi et ne serviront plus.
- Le code mesuré reste dans l'historique, au commit `9790bb5`. `scripts/essai_trois_formulations.py` relit les chiffres, sans appel au modèle.

## Limites

- Les 30 descriptions ont été écrites après lecture des fiches, comme les 24 premières.
- Elles sont plus difficiles : 19 % de leurs mots sont dans la fiche, contre 32 % pour les anciennes. On compare donc les deux versions entre elles,
  jamais avec le 13 sur 24 d'avant. [constaté]
- Une seule fiche est acceptée par description, même si une autre convient. La mesure reste sévère, mais de la même façon pour les deux versions.
- Même réussie, la piste ne change pas la note de l'examen : 23 sur 30 reste le résultat de la version 1.
