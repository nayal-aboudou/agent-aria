# ADR-0010 : le programme écrit le texte des refus

État : gardée pour la version 1 par décision de Nayal, seuil de l'examen manqué d'une réponse · 29/12/2026 · Exigences : EF-05, ENF-01

## Contexte

Quand il ne trouve pas, le modèle écrit souvent « la base ne contient aucun… » et l'explique de mémoire. Une phrase ajoutée à la consigne n'a pas
suffi : R14 en contenait encore dans 3 essais sur 5 (ADR-0006), D07 et D13 aussi (ADR-0009). [constaté]

C'est dangereux. Un responsable sécurité qui lit « la base ne contient pas cet accident » arrête de chercher, alors que la fiche existe peut-être.

## Proposition

1. **Pour un refus, le modèle écrit seulement `STATUT : REFUS`.** Ce qu'il ajoute va dans le journal, jamais à l'écran.
2. **Le programme rédige le refus** à partir des appels d'outils. Il ne dit que ce qui est vérifié :
   - un numéro qui n'existe pas ;
   - un lieu sous lequel aucun accident n'est enregistré ;
   - des mots qu'aucune fiche ne contient ;
   - les recherches faites sans rien retenir, les fiches lues, les comptages.
3. **Il rappelle la limite :** la recherche compare des mots, la fiche existe peut-être sous d'autres mots.
4. **Dans une réponse `SOURCES`,** le garde-fou refuse « la base ne contient pas… » et demande une correction.

Le dernier tour sans outil d'ADR-0009 est gardé avec ce changement : les deux sont mesurés ensemble.

## Critère, écrit avant de coder

Les quatre conditions d'ADR-0009 ne changent pas, et une cinquième s'ajoute. Mesure complète : 24 descriptions et 15 questions de réglage.

| | Avant | Il faut |
|---|---|---|
| 1. Descriptions sans aucune réponse | 9/24 | 2 au plus |
| 2. Fiche visée citée | 9/24 | 9 au moins |
| 3. Réponses fausses parmi celles du dernier tour, lues une par une | 2 sur 6 | 1 au plus |
| 4. Questions de réglage justes | 13/15 | 13 au moins |
| 5. Réponses affichées qui disent sans preuve que la base ne contient pas quelque chose | non compté | 0 |

Les conditions 1 et 2 se comparent à la version B du 27/12, la condition 3 aux 15 descriptions d'ADR-0009.

## Essai sur les réponses déjà obtenues, le 27/12/2026, sans appel au modèle

- **Précision du garde-fou :** 57 réponses `SOURCES` du journal, une seule signalée, D13. C'est la bonne. [constaté]
- **Refus réécrits :** les 17 refus du journal, refaits à partir de leurs appels d'outils, n'affirment plus aucune absence non vérifiée. [constaté]
- **Absences annoncées :** « montgolfière », « Comores » et « Moroni » sont absents des 65 760 fiches, le numéro 70123 aussi. Vérifié par un calcul
  qui n'utilise ni l'index ni les outils du projet. [constaté]

Pour lancer la mesure avec le vrai modèle : `scripts/mesurer_agent.py`, environ 210 appels et 15 minutes.

## Mesure du 28/12/2026

Version S, un seul passage : 24 descriptions et 15 questions de réglage. D07 a eu une panne du service Gemini, elle a été rejouée une fois. [constaté]

| | Il faut | Obtenu | |
|---|---|---|---|
| 1. Descriptions sans aucune réponse | 2 au plus | 0 | remplie |
| 2. Fiche visée citée | 9 au moins | **8** | **manquée** |
| 3. Réponses fausses parmi les 7 du dernier tour | 1 au plus | 0, ou 1 selon la note de D08 | remplie |
| 4. Questions de réglage justes | 13 au moins | 14, ou 15 selon la note de R04 | remplie |
| 5. Absences affirmées sans preuve | 0 | 0 | remplie |

**Le critère n'est pas atteint : il manque une fiche à la condition 2.** Le seuil ne change pas après coup.

Ce que la lecture des réponses montre :

- **Les refus tiennent.** Quatre des sept réponses du dernier tour sont des refus (D01, D05, D07, D20). Les absences annoncées en R13, R14 et R15 sont
  exactes, vérifiées sans l'index ni les outils du projet. [constaté]
- **La fiche visée est moins souvent trouvée.** Elle apparaît dans les recherches pour 8 descriptions, contre 13 pour la version B : 1 gagnée,
  6 perdues. Avec un seul passage, le hasard peut encore l'expliquer (test des signes, p = 0,125). [constaté] Sur D12, D13 et D14, l'agent s'est
  arrêté plus tôt, sur une fiche ressemblante. [constaté] Le changement de consigne en est peut-être la cause. [supposé]
- **ADR-0007 à surveiller :** elle demandait 12 fiches trouvées, mesurées avec la version B. Avec cette version, il y en a 8.
- **Un fait inventé hors du dernier tour, D12 :** « joint téflon endommagé ». La fiche 60119 dit seulement que la fuite est au niveau du joint. [constaté]
- **Cas douteux, D08 :** la méthode donnée est écrite dans les fiches 58087 et 56794, mais la fiche visée, 47346, n'est pas citée.
- **Cas douteux, R04 :** la réponse est bonne, mais « barreaux » et « bourrages » ne sont pas dans les trois fiches citées. [constaté]

**Un défaut de la mesure elle-même.** Dans 12 réponses, l'agent cite une autre fiche que celle visée. À la lecture, au moins 7 de ces fiches
correspondent aussi à la description. Exemple, D22 : la fiche 39511 raconte aussi une casse automobile en feu où les pompiers ont découpé le portail.
La mesure les compte pourtant comme ratées, pour toutes les versions. C'est une lecture rapide, pas une note : le score reste 8.

## Décision de Nayal, le 28/12/2026 : gardée par dérogation

Le critère disait de ne garder ce changement que si les cinq conditions étaient remplies. La condition 2 est manquée d'une fiche. **Le changement est
gardé quand même, à titre provisoire : c'est une exception assumée, pas une validation.**

- **Pourquoi :** 9 descriptions sur 24 restaient sans aucune réponse, il n'y en a plus. Et l'agent n'affirme plus d'absence sans preuve, ce qui était
  le défaut le plus dangereux.
- **Le risque accepté :** il trouve peut-être moins souvent la bonne fiche, 8 fois contre 13. Un seul passage ne permet pas de le dire.
- **Quand la dérogation prend fin :** à l'examen de l'étape 6, avec les seuils déjà fixés dans [DOC-01](../01-cadrage.md) : 24 bonnes réponses sur 30
  et 4 refus corrects sur 5. S'ils sont tenus, le changement est validé. Sinon, le résultat est publié tel quel et ce choix est revu.
- **D08 et R04 ne sont pas tranchées :** leur note ne change le résultat d'aucune condition.

## Résultat de l'examen, le 29/12/2026

| | Il faut | Obtenu | |
|---|---|---|---|
| Bonnes réponses | 24 sur 30 | 23 | **manqué** |
| Refus corrects | 4 sur 5 | 5 | rempli |

Les deux seuils devaient être tenus : le changement n'est pas validé, et le choix est à revoir. Le détail est dans le
[rapport](../../evaluation/rapport_examen.md).

## Décision de Nayal, le 29/12/2026 : gardée pour la version 1

**Le changement est gardé, même si le seuil de 24 est manqué d'une réponse.** Ce n'est pas une validation par la mesure : c'est un choix, et le
seuil ne change pas après coup.

- **Les refus attendus sont corrects :** 5 sur 5. [constaté]
- **Un refus à tort reste prudent :** en E04 et E11, la base permettait de répondre. L'agent n'a pas dit qu'elle ne contient rien, il a écrit que
  la fiche existe peut-être sous d'autres mots. [constaté]
- **Les erreurs viennent surtout de la recherche :** dans 5 des 7 réponses fausses (E01, E04, E09, E11, E12), la bonne fiche n'a jamais été ouverte.
  [constaté]
- **Ce que l'examen ne dit pas :** si ce changement fait trouver moins souvent la bonne fiche, 8 fois à la mesure du 28/12, contre 13 à celle
  du 27/12. L'ancienne version n'a pas passé l'examen, donc rien ne permet de comparer.

Pour la suite, la recherche s'améliore avec les questions de réglage ou de nouvelles descriptions, jamais avec les 30 questions d'examen.

## Options écartées

- **Une consigne plus insistante :** déjà essayée, sans garantie.
- **Renoter les réponses avec une grille plus large :** la grille aurait changé après avoir vu le résultat, pour un gain faible. L'examen, sur des
  questions neuves, répondra mieux.
- **Effacer la phrase fautive du texte du modèle :** C7 contrôle, il ne réécrit pas. Une phrase coupée peut changer le sens du reste.

## Ce que ça ne règle pas

- Le refus perd l'explication du modèle, même quand elle est bonne. Si une fiche existe mais ne donne pas l'information demandée, l'agent doit
  répondre `SOURCES` et citer cette fiche.
- Le garde-fou reconnaît des tournures. Une phrase vraiment inhabituelle peut passer.
- D07 et D13 ont inspiré ce changement et font partie des 24 descriptions. Seul l'examen de l'étape 6 sera une preuve neuve.
