# ADR-0007 : pas de recherche par le sens dans la version 1

État : proposition écartée selon le critère le 26/12/2026, confirmée avec l'agent le 27/12/2026 · Exigences : EF-01, ENF-04

## Contexte

Avec d'autres mots que ceux de la fiche, la recherche ne la place que 5 fois sur 24 dans les 10 premiers résultats ([DOC-07](../07-recherche.md)).
ADR-0002 avait prévu ce cas : recherche par le sens, seulement si les échecs mesurés la justifient.

## Proposition essayée

Un petit modèle transforme chaque texte en une liste de 384 nombres (un « embedding »). Deux textes de sens proche donnent des listes proches.
On cherche par les mots **et** par le sens, puis on fusionne les deux classements. Tout tourne sur le PC, sans abonnement ni envoi de données.

- Modèle : `multilingual-e5-small`, licence MIT, 118 Mo dans sa version compressée. [lu]
- Stockage : 65 760 fiches × 384 nombres × 4 octets, soit environ 100 Mo. [calculé]
- Durée du calcul pour toutes les fiches : 37 à 52 minutes selon le découpage. [estimé à partir d'un échantillon]

## Critère, fixé avant l'essai

On la garde seulement si les trois conditions sont remplies :

1. au moins 12 fiches sur 24 dans les 10 premiers résultats ;
2. toujours 6 sur 6 sur les questions du réglage ;
3. toujours moins de 200 ms par recherche.

## Résultat de l'essai

Cas volontairement favorable au sens : les mots cherchent dans les 65 760 fiches, le sens dans 6 032 seulement, qui contiennent toutes les
fiches visées.

| Méthode | Réglage : 10 premiers | Autres mots : 10 premiers | Autres mots : 50 premiers |
|---|---|---|---|
| Mots | 6/6 | 5/24 | 8/24 |
| Sens | 6/6 | 1/24 | 9/24 |
| Fusion des deux | 6/6 | **7/24** | 11/24 |

**La condition 1 n'est pas remplie : 7 au lieu de 12.** Sur la base entière, le sens aurait onze fois plus de fiches à départager : le score
serait sans doute plus bas. On n'a donc pas lancé le calcul complet, et la condition 3 n'a pas été mesurée.

Pour refaire l'essai : `scripts/essai_recherche_par_sens.py`, environ 5 minutes.

## Décision

On garde la recherche par mots seule. À l'étape 5, on mesurera sur les mêmes 24 descriptions si l'agent fait mieux en reformulant la demande.

## Ce que l'essai ne prouve pas

- Un modèle plus gros, ou la version non compressée de celui-ci (470 Mo), ferait peut-être mieux.
- Le modèle n'est pas mauvais : entre les 24 fiches visées seules, il met la bonne en premier 17 fois. Il sépare mal des milliers de fiches qui
  se ressemblent.

## Options écartées avant l'essai

| Option | Pour | Contre ici |
|---|---|---|
| Embeddings d'un service en ligne | souvent meilleurs | payant, clé à gérer, dépend d'un fournisseur |
| Liste de synonymes écrite à la main | simple à expliquer | sans fin, et réglée sur nos 24 exemples |

## Conséquences

- L'installation reste légère : aucune bibliothèque à ajouter.
- Quand l'utilisateur emploie d'autres mots que la fiche, la recherche dépendra de la reformulation par l'agent.

## À revoir si

L'agent de l'étape 5 retrouve moins de 12 des 24 fiches, même en reformulant.

## Mesure avec l'agent : règles écrites avant de la lancer, le 27/12/2026

**Question :** quand l'agent écrit lui-même ses recherches, retrouve-t-il la bonne fiche ? Et l'index au singulier (version F de
[DOC-07](../07-recherche.md), section 7) l'aide-t-il plus que la recherche actuelle (version B) ?

1. **Demande posée :** « Retrouve la fiche de cet accident : » suivi de la description, pour les 24 descriptions et les deux versions.
2. **Fiche retrouvée :** la fiche visée est dans les 10 premiers résultats d'au moins une recherche de l'agent.
3. **Seuil :** au moins 12 fiches sur 24. En dessous, cet ADR est à revoir.
4. **B ou F :** F est gardée seulement si elle retrouve au moins 3 fiches de plus que B. Sinon on garde B, la plus simple.
5. **Une seule chose change :** l'index. Même modèle, même consigne, mêmes limites, versions B et F posées en alternance.
6. **Panne technique** (réseau, quota) : la question est rejouée. Une limite de tours atteinte n'est pas une panne : elle compte.

On note aussi, sans que cela décide : la fiche citée dans la réponse finale, et le nombre de tours.

## Résultat de la mesure avec l'agent, le 27/12/2026

48 demandes, un seul passage, aucune panne, 282 appels au modèle, 20 minutes. [constaté]

| | B, recherche actuelle | F, index au singulier |
|---|---|---|
| Fiche retrouvée | **13/24** | 10/24 |
| Fiche visée citée dans la réponse | 9/24 | 6/24 |
| Aucune réponse : 8 tours atteints | 9/24 | 9/24 |

**Décision selon les règles :**

- **Seuil atteint : 13 pour 12 demandées.** La décision de cet ADR est confirmée : pas de recherche par le sens dans la version 1. Avec la
  phrase brute, la même recherche ne trouvait que 5 fiches : reformuler et relancer en fait trouver 8 de plus.
- **F n'est pas gardée :** il lui fallait 16 fiches, elle en a 10.

**Limites :**

- Une des 13 fiches, celle de D08, n'est apparue qu'au 8e et dernier tour : l'agent ne pouvait plus la lire. Le score utile est 12.
- Le seuil est passé d'une seule fiche, sur un seul passage. Un autre passage pourrait donner 11 ou 15. [supposé]
- L'écart entre B et F ne prouve pas que F est moins bonne : 4 descriptions réussies par B seule, 1 par F seule. Le hasard donne un écart
  pareil environ 4 fois sur 10 (test du signe, p = 0,375). On garde B parce que F n'a rien prouvé, pas parce qu'elle a perdu.
- « Citée » est un compte sévère. Parfois l'agent cite une autre fiche qui correspond aussi à la description : pour D22, une casse automobile
  dont les pompiers ont découpé le portail. On ne corrige pas le compte après coup.

**Ce que la mesure révèle :** le premier défaut n'est plus la recherche, mais l'arrêt. Dans 9 cas sur 24, l'agent cherche jusqu'à la limite de
8 tours et l'utilisateur ne reçoit rien. Dans 4 de ces cas (version B), la bonne fiche était dans ses résultats ; pour D10, il l'avait même lue.

Pour relire ces chiffres sans appel au modèle : `scripts/mesurer_agent.py --bilan`. La suite est dans
[ADR-0009](0009-reponse-au-dernier-tour.md).
