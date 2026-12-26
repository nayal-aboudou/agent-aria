# Cadrage et méthode

`DOC-01` · Version 1.1 · État : validé · 26/12/2026

## 1. Le problème

Un responsable sécurité prépare un chantier ou étudie un site industriel. Des accidents semblables ont déjà eu lieu, mais
ils sont noyés dans plus de 60 000 fiches. Il lui faut les cas proches, leurs causes et les précautions, avec les sources.

**Hypothèse à vérifier :** un agent qui choisit lui-même ses outils répond mieux qu'une simple recherche par mots-clés.
Si la mesure dit le contraire, on l'écrit dans le README.

## 2. Périmètre de la version 1

| Dedans | Dehors |
|---|---|
| Questions en français sur la base ARIA | Autres bases d'accidents |
| Recherche, lecture d'une fiche, comptages | Prédiction d'accidents |
| Réponse avec numéros ARIA cités | Avis réglementaire ou étude de dangers officielle |
| Refus quand la base ne contient rien | Interface soignée, comptes utilisateurs, hébergement |

## 3. Les données

| Point | Constat du 26/12/2026 (page lue, fichier pas encore ouvert) |
|---|---|
| Source | Base ARIA complète, publiée par le BARPI (ministère français) sur data.gouv.fr |
| Version | 21/10/2026, un seul fichier CSV de 86,9 Mo |
| Volume annoncé | plus de 60 000 accidents ou incidents |
| Réutilisation | **usage non commercial seulement, source BARPI à citer** |
| Alerte | data.gouv.fr n'arrive pas à afficher l'aperçu : nombre de colonnes irrégulier avec le séparateur « ; » |

Page : https://www.data.gouv.fr/datasets/mise-a-disposition-de-lintegralite-de-la-base-aria-analyse-recherche-et-information-sur-les-accidents-du-barpi

Conséquences :
- un projet personnel de portfolio est possible, un produit vendu non ;
- le dépôt GitHub contient un script de téléchargement, pas les données ;
- l'ancienne source (copie non officielle, figée en octobre 2020) est abandonnée.

## 4. Ce qu'on appelle « réussi »

Objectifs proposés, fixés **avant** de mesurer. On ne les baisse pas après coup.

| Mesure | Comment | Objectif |
|---|---|---|
| Citations valides | un programme vérifie que chaque numéro cité existe et a bien été consulté par l'agent | 100 % |
| Bonnes réponses | comparaison avec la réponse attendue, relue par Nayal | au moins 24 sur 30 |
| Refus corrects | questions sans réponse dans la base | au moins 4 sur 5 |
| Recherche seule | la bonne fiche est dans les 10 premiers résultats | mesurée d'abord, objectif fixé ensuite |
| Coût et durée | par question | mesurés et publiés |

## 5. Les étapes

On ne passe à la suivante que si la condition est remplie.

| # | Étape | Livrable | Condition de passage | Ce que Nayal sait expliquer |
|---|---|---|---|---|
| 0 | Cadrage | ce document | validé par Nayal | le problème, les limites, les critères |
| 0 bis | Architecture | exigences, architecture, décisions, matrice de traçabilité | validée par Nayal, contrôle automatique au vert | chaque composant et chaque compromis |
| 1 | Données | script de téléchargement, rapport qualité | lignes, colonnes, vides, doublons et dates comptés ; lignes cassées expliquées | d'où viennent les données et leurs défauts |
| 2 | Questions | 15 questions de réglage + 30 questions d'examen | réponses vérifiées dans la base, sans IA | pourquoi séparer réglage et examen |
| 3 | Recherche | base SQLite, recherche plein texte | score mesuré sur les 15 questions | comment un résultat est classé (BM25) |
| 4 | Outils | `chercher_accidents`, `lire_fiche`, `compter` | tests automatiques au vert, sans IA | pourquoi l'IA n'écrit pas de SQL libre |
| 5 | Agent | boucle modèle + outils, garde-fous | les 15 questions passent, chaque appel est journalisé | la boucle, ligne par ligne |
| 6 | Examen | résultats sur les 30 questions, analyse des erreurs | passé **une seule fois**, chiffres publiés tels quels | chaque erreur et sa cause |
| 7 | Livraison | README, page de démonstration, dépôt GitHub | une autre personne peut le relancer | tout, sans notes |

### Les 45 questions

| Type | Réglage | Examen |
|---|---|---|
| Trouver des cas proches | 6 | 12 |
| Compter | 4 | 8 |
| Lire une fiche précise | 2 | 5 |
| Rien dans la base (il faut refuser) | 3 | 5 |

- Nayal écrit ou valide chaque question et chaque réponse attendue.
- Surtout des accidents peu connus : un modèle connaît déjà AZF, cela ne prouverait rien sur l'agent.

## 6. Règles de travail

1. **Un changement à la fois**, mesuré avant et après. Pas de gain mesuré, pas d'ajout.
2. **Le plus simple d'abord** : recherche plein texte, puis recherche par le sens (embeddings) seulement si les échecs le justifient.
3. **Chaque affirmation étiquetée** : constaté, lu, ou supposé.
4. **Les 30 questions d'examen ne servent jamais à régler l'agent.**
5. **Une décision = une fiche** dans le dossier `decisions/`, avec sa raison.
6. **Fin d'étape** : Nayal répond à trois questions d'entretien sur l'étape, puis on enregistre dans Git.
7. Aucune clé ni donnée dans le dépôt. Rien n'est publié sans l'accord de Nayal.

## 7. Risques

| Risque | Réponse |
|---|---|
| CSV mal formé | étape 1 consacrée au contrôle, aucune ligne supprimée sans être comptée |
| L'agent invente un accident | numéros vérifiés par programme, réponse bloquée si un numéro est faux |
| Un texte de fiche influence l'agent | le contenu des fiches est traité comme une donnée, jamais comme une consigne |
| Facture du modèle | plafond de dépense, coût mesuré sur 3 questions avant de lancer les 45 |
| Manque de temps ce week-end | s'arrêter à la fin d'une étape ; le CV reste « in progress » tant que l'étape 6 n'est pas faite |

## 8. Décisions

Chaque choix a sa fiche, avec les options écartées. La liste est dans le [registre](README.md).

Dépôt placé hors de OneDrive, pour ne pas synchroniser environ 300 Mo de données (supposé) et une base ouverte.
