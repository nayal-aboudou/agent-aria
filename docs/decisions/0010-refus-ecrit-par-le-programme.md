# ADR-0010 : le programme écrit le texte des refus

État : proposée, à mesurer · 27/12/2026 · Exigences : EF-05, ENF-01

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

## Options écartées

- **Une consigne plus insistante :** déjà essayée, sans garantie.
- **Effacer la phrase fautive du texte du modèle :** C7 contrôle, il ne réécrit pas. Une phrase coupée peut changer le sens du reste.

## Ce que ça ne règle pas

- Le refus perd l'explication du modèle, même quand elle est bonne. Si une fiche existe mais ne donne pas l'information demandée, l'agent doit
  répondre `SOURCES` et citer cette fiche.
- Le garde-fou reconnaît des tournures. Une phrase vraiment inhabituelle peut passer.
- D07 et D13 ont inspiré ce changement et font partie des 24 descriptions. Seul l'examen de l'étape 6 sera une preuve neuve.
