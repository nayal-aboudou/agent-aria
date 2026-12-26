# ADR-0007 : essayer la recherche par le sens, en plus des mots

État : proposée · 26/12/2026 · Exigences : EF-01, ENF-04

## Contexte

Avec d'autres mots que ceux de la fiche, la recherche ne la place que 5 fois sur 24 dans les 10 premiers résultats ([DOC-07](../07-recherche.md)).
ADR-0002 avait prévu ce cas : recherche par le sens, seulement si les échecs mesurés la justifient.

## Proposition

Un petit modèle transforme chaque texte en une liste de 384 nombres (un « embedding »). Deux textes de sens proche donnent des listes proches.
On cherche par les mots **et** par le sens, puis on fusionne les deux classements. Tout tourne sur le PC, sans abonnement ni envoi de données.

- Modèle : `multilingual-e5-small`, licence MIT, 118 Mo dans sa version compressée. [lu]
- Stockage : 65 760 fiches × 384 nombres × 4 octets, soit environ 100 Mo. [calculé]
- Durée du calcul pour toutes les fiches : inconnue. À mesurer d'abord sur 200 fiches.

## Critère, fixé avant l'essai

On la garde seulement si les trois conditions sont remplies :

1. au moins 12 fiches sur 24 dans les 10 premiers résultats ;
2. toujours 6 sur 6 sur les questions du réglage ;
3. toujours moins de 200 ms par recherche.

## Options écartées pour l'instant

| Option | Pour | Contre ici |
|---|---|---|
| Laisser le modèle de l'étape 5 trouver les synonymes | rien à installer | on ne le mesure qu'à l'étape 5, et chaque essai se paie |
| Embeddings d'un service en ligne | souvent meilleurs | payant, clé à gérer, dépend d'un fournisseur |
| Liste de synonymes écrite à la main | simple à expliquer | sans fin, et réglée sur nos 24 exemples |

## Conséquences

- Trois bibliothèques et un modèle à télécharger, donc une installation plus lourde.
- La fusion est plus difficile à expliquer que BM25 seul.

## À revoir si

L'agent de l'étape 5 trouve aussi bien les fiches en reformulant lui-même la demande.
