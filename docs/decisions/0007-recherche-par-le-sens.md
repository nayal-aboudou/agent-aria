# ADR-0007 : pas de recherche par le sens dans la version 1

État : essai fait, proposition écartée selon le critère · 26/12/2026 · Exigences : EF-01, ENF-04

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
