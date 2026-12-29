# ADR-0009 : au dernier tour, l'agent doit répondre

État : refusée seule selon le critère, gardée avec ADR-0010 pour la version 1 · 29/12/2026 · Exigences : EF-05, ENF-05

## Contexte

Mesure du 27/12/2026 ([ADR-0007](0007-recherche-par-le-sens.md)) : dans 9 cas sur 24, l'agent cherche jusqu'à la limite de 8 tours et l'utilisateur
ne reçoit rien. Dans 4 de ces cas, la bonne fiche était dans ses résultats. [constaté]

Une recherche faite au 8e tour est toujours perdue : l'agent n'a plus de tour pour la lire. C'est le cas de D08, comptée « retrouvée » par la
règle du 27/12. Sans elle, le score utile était de 12 sur 24, et non 13. [constaté]

## Proposition

Le 8e tour ne sert plus à chercher, mais à répondre. Le programme fait deux choses :

1. il interdit les outils pour cet appel : le modèle ne peut plus qu'écrire ;
2. il ajoute un message : réponds avec ce que tu as vu, ou dis que tu n'as pas trouvé.

Les garde-fous d'ADR-0005 et d'ADR-0008 contrôlent cette réponse comme les autres. Si elle est refusée, il n'y a plus de tour pour la corriger :
l'utilisateur reçoit le message de limite, comme avant.

## Critère, écrit avant de coder

Même mesure que le 27/12, avec la recherche actuelle seule et un seul passage, puis les 15 questions de réglage. On garde le changement seulement
si les quatre conditions sont remplies :

| | Avant | Il faut |
|---|---|---|
| 1. Descriptions sans aucune réponse | 9/24 | 2 au plus |
| 2. Fiche visée citée | 9/24 | 9 au moins |
| 3. Réponses fausses parmi celles du dernier tour, lues une par une | sans objet | 1 au plus |
| 4. Questions de réglage justes | 13/15 | 13 au moins |

Une réponse est fausse si elle invente un fait, ou si elle présente comme la bonne une fiche qui contredit la description. Une fiche voisine
annoncée comme voisine n'est pas fausse. Nayal tranche les cas douteux.

Précision ajoutée après l'essai de branchement et avant la mesure : un fait qui n'est pas écrit dans la fiche compte comme inventé, même s'il
est plausible.

La condition 3 est la plus importante : une réponse fausse est pire que pas de réponse.

## Options écartées

- **Seulement prévenir le modèle par un message :** une consigne n'est pas une garantie. On l'a vu avec R14 (ADR-0006).
- **Augmenter la limite de tours :** l'agent tournerait plus longtemps, sans forcément s'arrêter.
- **Montrer les fiches trouvées sans réponse rédigée :** possible plus tard sur la page, mais ne dit pas si elles conviennent.

## Essai de branchement, le 27/12/2026

9 appels au vrai modèle, sur des questions inventées pour l'essai, avec une limite ramenée à 3 tours puis à 1. Ce n'est pas la mesure.

- Même question, sans message ajouté : avec les outils permis, le modèle cherche ; avec les outils interdits, il écrit. L'interdiction vient
  donc bien du réglage, pas du message. [constaté]
- Accident connu : réponse avec trois fiches. Accident absent de la base : refus clair. [constaté]
- Dans la première réponse, le modèle écrit « ni blessé » pour ARIA 31586. La fiche ne le dit pas. [constaté] Il l'a sans doute déduit de
  l'échelle européenne, ce que la consigne interdit. [supposé]
- Sans aucune recherche possible, le modèle a quand même écrit « J'ai cherché un accident… ». Le texte des refus devra donc venir du programme,
  à partir de la liste des recherches. C'est une correction à part.

Pour relire les chiffres sans appel au modèle : `scripts/mesurer_agent.py --bilan`, version R.

## Mesure du 27/12/2026, arrêtée à 15 descriptions

Arrêtée par la limite gratuite de Gemini : 500 appels par jour, annoncés dans le message d'erreur. [constaté] 15 descriptions sur 24 ont leur
réponse.

| Sur les 15 mêmes descriptions | Avant | Avec ce changement |
|---|---|---|
| Sans aucune réponse | 7 | 0 |
| Fiche visée citée | 6 | 8 |
| Réponses du dernier tour | sans objet | 6 : D01, D05, D07, D08, D10, D13 |

Cas douteux : D07 et D13. L'agent y écrit que « la base ne contient pas » la fiche ou l'élément cherché, alors que la fiche visée existe. Il n'a
le droit de dire que ce qu'il a cherché.

**Décision de Nayal, le 27/12/2026 : ces deux réponses sont fausses.** Cela fait 2 réponses fausses pour 1 permise : la condition 3 n'est pas
remplie et ce changement n'est pas gardé seul. Finir la mesure ne changerait pas ce résultat. L'idée est reprise avec un refus écrit par le
programme : [ADR-0010](0010-refus-ecrit-par-le-programme.md).
