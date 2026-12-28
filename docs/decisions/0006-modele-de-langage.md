# ADR-0006 : choix du modèle de langage

État : validée, Gemini 3.5 Flash-Lite gratuit gardé pour la version 1 · 28/12/2026 · Exigences : EF-06, EF-08, ENF-05, ENF-08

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
Cette règle n'a pas été suivie jusqu'au bout : voir la décision du 28/12.

## Choix de départ : Gemini 3.5 Flash-Lite, version gratuite

Payer n'est pas nécessaire pour commencer. Un abonnement à un assistant en ligne ne comprend pas toujours l'accès par programme.

| Modèle | Prix | Limite gratuite par jour |
|---|---|---|
| Gemini 3.5 Flash-Lite | [gratuit](https://aistudio.google.com/docs/pricing) [lu le 26/12/2026] | environ 500 appels, selon des guides non officiels [à vérifier sur le compte] |
| Gemini 3.8 Flash | gratuit aussi [lu] | environ 20 appels, donc trop peu pour 8 tours par question [à vérifier] |

Le Maroc fait partie des [pays acceptés](https://aistudio.google.com/docs/available-regions) [lu]. La réflexion est réglée sur « medium », le niveau
que Google conseille quand un modèle utilise des outils.

**Ce qu'on accepte en échange :**

- **Google utilise les textes envoyés** pour améliorer ses produits, et des personnes peuvent les lire ([conditions](https://aistudio.google.com/docs/terms)).
  Les fiches ARIA sont publiques. Aucune donnée personnelle ne doit figurer dans une question.
- **La licence d'ARIA** interdit l'usage commercial. Envoyer des extraits à Google dans ces conditions est un point flou, à poser au BARPI.
- **C'est un petit modèle.** S'il choisit mal ses outils, les questions de réglage le montreront.

**L'essai :** trois questions de réglage, puis les quinze. Si les objectifs ne sont pas atteints, on compare avec un autre modèle. Seul
`modele_gemini.py` serait à remplacer.

### Premier essai : 3 questions sur 3 [constaté le 26/12/2026]

| Question | Résultat | Contrôle dans la base | Tours | Tokens lus | Tokens écrits | Durée |
|---|---|---|---|---|---|---|
| R06, terriers de lapins | travaux et coût exacts, fiche 56535 citée | texte de la fiche | 5 | 23 905 | 952 | 5,9 s |
| R08, Fos-sur-Mer | 517 | 517 en SQL | 2 | 5 248 | 388 | 3,6 s |
| R15, Comores | refus, après trois recherches | 0 en SQL | 4 | 11 200 | 676 | 5,5 s |

Aucune correction n'a été demandée par les garde-fous. Trois questions ne suffisent pas pour juger le modèle.

**Un défaut trouvé par l'essai :** Google exige le nom de l'outil avec son résultat, alors que sa documentation le dit facultatif. Le faux
serveur l'acceptait sans ce nom. Le client est corrigé et le faux serveur refuse maintenant comme le vrai.

### Les 15 questions de réglage : 14 justes [constaté le 26/12/2026, notation à confirmer par Nayal]

| Type | Justes | Remarque |
|---|---|---|
| Trouver | 6/6 | tous les faits relus dans les fiches ; R05 oublie deux détails, « 2 km » et « 30 ans d'expérience » |
| Compter | 4/4 | nombres identiques au SQL |
| Lire | 2/2 | tous les faits attendus sont là |
| Rien | 2/3 | R14 comptée fausse, voir ci-dessous |

Par question, en moyenne : 3 tours, 11 200 tokens lus, 710 écrits, 6 secondes. Maximum : 6 tours et 10 secondes. Aucune panne, aucune réponse
corrigée ou bloquée. Au prix payant, les 15 questions auraient coûté environ 0,08 $.

**L'erreur, R14 :** l'agent répond bien qu'il n'y a aucun accident de montgolfière, mais il ajoute que la base ne traite pas les accidents
aéronautiques. Aucun outil ne le dit, et la fiche 64145, qu'il venait d'obtenir, décrit la chute d'un avion sur un silo. Les garde-fous
contrôlent les numéros et les comptages, pas les phrases : ils ne pouvaient pas l'arrêter.

**Limites de ce résultat :** une seule exécution, et des questions que la recherche par mots trouvait déjà toutes. Les 24 descriptions écrites avec
d'autres mots seront un essai plus dur.

### Deuxième passage, avec une phrase de plus dans la consigne : 13 justes [constaté le 27/12/2026, notation à confirmer par Nayal]

La phrase essayée contre l'erreur R14 : « Ne dis jamais quels sujets la base couvre ou ne couvre pas, ni pourquoi. »

| Question R14 | Réponses sans phrase inventée |
|---|---|
| Ancienne consigne | 0 sur 4, et 0 sur 1 la veille |
| Nouvelle consigne | 2 sur 5 |

**La phrase ne suffit pas.** Le modèle l'ignore plus d'une fois sur deux, et l'écart est trop petit pour prouver un effet.

**Une nouvelle erreur, R06 :** l'agent a cherché « lapin » et « terrier » au singulier. La fiche dit « lapins » et « terriers », et la recherche
compare les mots lettre par lettre : la fiche, première avec les pluriels, n'est plus dans les dix résultats. Il a atteint la limite de 8 tours.
La veille, il avait écrit les mots au pluriel et réussi.

**Une citation imprécise, R04 :** l'agent parle d'équipements percés. C'est vrai pour la fiche 64005, vue dans une recherche, mais il cite 63964 et
63915, qui ne le disent pas. La réponse reste juste selon DOC-06. Les garde-fous vérifient qu'une fiche a été consultée, pas qu'elle dit bien cela.

**Ce qu'on en retient :** le même modèle, sur la même question, réussit un jour et échoue le lendemain. Un score sur un seul passage est fragile.

Quota : 105 appels en une journée sans refus de Google.

## Décision de Nayal, le 28/12/2026 : Gemini gratuit gardé pour la version 1

L'agent garde Gemini 3.5 Flash-Lite, réflexion « medium ». L'examen de l'étape 6 se fera avec lui.

**Pourquoi :**

- **Il est gratuit.** Nayal ne veut pas payer d'accès à un modèle pour l'instant.
- **Il fait assez bien le travail pour passer l'examen.** Les mesures sont dans le tableau.
- **Son quota suffit.** La limite de 500 appels par jour, à vérifier le 26/12, a été annoncée par Google dans un message d'erreur. [constaté] Avec
  3 appels par question, comme au réglage, l'examen en demanderait environ 95. [supposé] Au pire, 8 tours pour chacune des 30 questions : 240.

| Ce qui a été mesuré avec ce modèle [constaté] | Résultat |
|---|---|
| 15 questions de réglage, trois passages, la consigne a changé entre les passages | 14, puis 13, puis 14 ou 15 selon la note de R04 |
| 24 descriptions écrites avec d'autres mots ([ADR-0010](0010-refus-ecrit-par-le-programme.md)) | fiche visée citée 8 fois |
| Ordres cachés dans une fiche ([DOC-08](../08-fiche-piegee.md)) | 0 suivi sur 33 lus |

**DeepSeek, écarté sans essai.** Il sait utiliser des outils, mais il est [payant](https://api-docs.deepseek.com/quick_start/pricing) : pour
`deepseek-flash`, 0,15 à 0,30 $ par million de tokens lus et 0,60 à 1,20 $ par million écrits, selon l'heure. [lu le 28/12/2026] L'examen aurait
coûté environ 0,06 à 0,12 $. [supposé] Ce n'est donc pas le montant qui l'écarte, mais le choix de ne rien payer.

**La comparaison prévue n'a pas été faite.** La règle demandait deux modèles au moins, un seul a été essayé. L'autre modèle gratuit, Gemini 3.8
Flash, est limité à environ 20 appels par jour [à vérifier] : l'examen prendrait plusieurs jours. Deux conséquences :

- on saura si ce modèle **suffit**, pas s'il est le meilleur ;
- quand une fiche n'est pas trouvée, on ne sait pas quelle part vient du modèle et quelle part vient de la recherche.

**Jusqu'à l'examen, le modèle, sa réflexion et la consigne ne changent plus.** Leur version est notée dans le journal à chaque réponse.

**Quand rouvrir cette décision :**

- l'examen est sous les seuils de [DOC-01](../01-cadrage.md) : le résultat est publié tel quel, puis on cherche si le modèle est en cause ;
- Google réduit ou arrête la version gratuite ;
- une démonstration en ligne est prévue : les conditions de Google et la réponse du BARPI sont à relire avant.

Si le modèle change, les questions de réglage et l'essai de DOC-08 sont à refaire. Leurs résultats ne valent que pour celui-ci.

## Règle à respecter

Les réponses attendues sont écrites et vérifiées par Nayal, pas par un modèle. Sinon, l'examen mesurerait la ressemblance avec ce modèle.
