# ADR-0006 : choix du modèle de langage

État : Gemini gratuit choisi par Nayal pour commencer, 3 questions réussies sur 3, à confirmer sur les 15 de réglage · 26/12/2026 · Exigences : EF-06, EF-08, ENF-05, ENF-08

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

## Règle à respecter

Les réponses attendues sont écrites et vérifiées par Nayal, pas par un modèle. Sinon, l'examen mesurerait la ressemblance avec ce modèle.
