# Protocole d'évaluation

`DOC-06` · Version 1.4 · État : ajout à valider · 30/12/2026

Les questions et les réponses attendues sont dans [questions.md](../evaluation/questions.md).

## 1. Deux lots séparés

- **Réglage, 15 questions.** On les rejoue autant qu'on veut pour améliorer la recherche et l'agent.
- **Examen, 30 questions.** Passé une seule fois, à l'étape 6. On publie le résultat tel quel.

Si on réglait l'agent sur l'examen, la note mesurerait notre patience, pas la qualité de l'agent.

**Un troisième lot, pour la recherche seule :** 24 descriptions écrites avec d'autres mots que la fiche visée. Elles servent au réglage. Aucune
n'utilise une fiche des 45 questions. Résultats dans [DOC-07](07-recherche.md).

**Un quatrième lot, après l'examen :** 30 nouvelles descriptions, tirées au sort et utilisées une seule fois, pour mesurer
[ADR-0012](decisions/0012-mieux-retrouver-avec-d-autres-mots.md). La mise au point se fait sur les 24 anciennes. L'examen ne sert à rien de tout cela.
Ce lot a servi le 30/12/2026 : il ne peut plus mesurer une autre version.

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

## 6. Comment l'examen est passé

Règles écrites avant l'examen, dans `scripts/passer_examen.py`.

**Une seule fois.** La première réponse compte, jamais la meilleure. Une question qui a sa réponse n'est plus posée. Le programme s'arrête si
l'agent, la base ou les questions changent en route, et refuse de commencer si un fichier n'est pas dans Git.

| Ce qui arrive | Compté comme |
|---|---|
| Panne du fournisseur, fin du quota gratuit, arrêt au clavier | rien : la question est reposée, et les pannes sont comptées à part |
| Limite atteinte, réponse bloquée, plantage de l'agent | faux |

**Le programme tranche seul ce qui est certain :**

| Cas | Note |
|---|---|
| Refus d'une question « rien » | juste |
| Refus d'une autre question, ou accident à trouver sans fiche citée | faux |
| Comptage : le bon nombre, et aucun autre | juste |
| Comptage : un nombre, mais pas celui de la base | faux |
| Tout le reste | à lire |

Un refus est juste sans lecture parce que son texte est écrit par le programme (ADR-0010). Avec l'ancien agent, cette règle aurait été
trop généreuse : pour R14, le modèle refusait bien, mais ajoutait une phrase inventée.

**Les réponses à lire.** Environ 20 sur 30 [supposé, d'après le réglage : 9 sur 15]. Règle :

1. Chaque réponse est comparée à la réponse attendue et au texte de la fiche, avec l'aide d'un assistant. La raison est écrite.
2. Au moindre doute, Nayal lit et tranche.
3. Le rapport dit quelles notes viennent du programme et lesquelles viennent d'une lecture.
4. Une lecture ne peut pas changer une note donnée par le programme.

**Limite :** l'examen ne peut pas être rejoué par accident, mais effacer le journal le permettrait. La preuve publique est le rapport, ajouté à
Git le jour même.

**Contrôle avant l'examen** [constaté le 28/12/2026] : sur les 15 dernières réponses du réglage, 6 notées justes par le programme et 9 à lire,
sans contradiction avec la notation faite à la main. Essai réel sur R07 et R13 : 2 justes, 6 appels.
