# Registre des documents

Point d'entrée de la documentation. Un document absent de ce registre n'existe pas pour le projet.

## Documents

| ID | Document | Version | État | Date |
|---|---|---|---|---|
| DOC-01 | [Cadrage et méthode](01-cadrage.md) | 1.1 | validé | 26/12/2026 |
| DOC-02 | [Exigences](02-exigences.md) | 1.0 | validé | 26/12/2026 |
| DOC-03 | [Architecture](03-architecture.md) | 1.15 | ajout à valider | 30/12/2026 |
| DOC-04 | [Matrice de traçabilité](04-tracabilite.md) | 1.22 | ajout à valider | 31/12/2026 |
| DOC-05 | [Rapport qualité des données](05-qualite-donnees.md) | 1.2 | ajout à valider | 31/12/2026 |
| DOC-06 | [Protocole d'évaluation](06-evaluation.md) | 1.4 | ajout à valider | 30/12/2026 |
| DOC-07 | [Mesure de la recherche](07-recherche.md) | 0.4 | en rédaction | 27/12/2026 |
| DOC-08 | [Essai de la fiche piégée](08-fiche-piegee.md) | 1.0 | critère atteint au second essai | 28/12/2026 |

## Décisions

| ID | Sujet | État |
|---|---|---|
| [ADR-0001](decisions/0001-source-officielle.md) | Base officielle du BARPI | validée |
| [ADR-0002](decisions/0002-sqlite-fts5.md) | SQLite et recherche plein texte | validée |
| [ADR-0003](decisions/0003-boucle-ecrite-a-la-main.md) | Boucle écrite à la main | validée |
| [ADR-0004](decisions/0004-outils-sans-sql-libre.md) | Outils contrôlés, pas de SQL libre | validée |
| [ADR-0005](decisions/0005-citations-verifiees-par-programme.md) | Citations vérifiées par programme | validée |
| [ADR-0006](decisions/0006-modele-de-langage.md) | Modèle de langage | validée : Gemini gratuit gardé pour la version 1, sans comparaison avec un second modèle |
| [ADR-0007](decisions/0007-recherche-par-le-sens.md) | Pas de recherche par le sens dans la version 1 | écartée après essai |
| [ADR-0008](decisions/0008-statut-de-la-reponse.md) | La réponse annonce son statut | proposée |
| [ADR-0009](decisions/0009-reponse-au-dernier-tour.md) | Au dernier tour, l'agent doit répondre | refusée seule selon le critère, gardée avec ADR-0010 pour la version 1 |
| [ADR-0010](decisions/0010-refus-ecrit-par-le-programme.md) | Le programme écrit le texte des refus | gardée pour la version 1 par décision de Nayal, seuil de l'examen manqué d'une réponse |
| [ADR-0011](decisions/0011-autre-nombre-signale.md) | L'outil signale le pluriel ou le singulier qui existe | gardée, critère atteint |
| [ADR-0012](decisions/0012-mieux-retrouver-avec-d-autres-mots.md) | Mieux retrouver une fiche décrite avec d'autres mots | piste 1 écartée selon le critère et retirée, piste 2 en réserve |
| [ADR-0013](decisions/0013-page-locale-sans-dependance.md) | Page web locale, sans dépendance | proposée |

## Règles

1. **Identifiants fixes** : DOC, ADR, EF, ENF, C et T ne sont jamais réutilisés.
2. **Versions** : 0.x en rédaction, 1.0 à la validation par Nayal, 1.x pour un ajout, 2.0 si le sens change.
3. **Une décision validée ne se réécrit pas.** Si elle change, une nouvelle fiche la remplace et l'ancienne pointe vers elle.
4. **Un commit par sujet**, avec l'identifiant concerné : `DOC-03 : ajout du circuit d'évaluation`.
5. **La matrice est mise à jour dans le même commit** que le code ou le test qu'elle décrit.
6. **Contrôle automatique** avant chaque commit : `python scripts/verifier_tracabilite.py`.

## Historique

| Date | Document | Version | Changement |
|---|---|---|---|
| 26/12/2026 | DOC-01 | 1.0 | Cadrage lu et accepté par Nayal |
| 26/12/2026 | DOC-01 | 1.1 | Étape d'architecture ajoutée à la demande de Nayal, décisions déplacées dans des fiches |
| 26/12/2026 | DOC-02, DOC-03, DOC-04 | 0.1 | Première rédaction |
| 26/12/2026 | ADR-0001 à ADR-0006 | | Première rédaction |
| 26/12/2026 | DOC-02, DOC-03, DOC-04 | 1.0 | Architecture acceptée par Nayal, fin de l'étape 0 bis |
| 26/12/2026 | ADR-0001 à ADR-0005 | | Validées. ADR-0006 reste ouverte |
| 26/12/2026 | DOC-03 | 1.1 | Dossier `sources/` ajouté au rangement du code |
| 26/12/2026 | DOC-04 | 1.1 | T-18 ajouté pour EF-07 |
| 26/12/2026 | DOC-05 | 0.1 | Première rédaction, fichier officiel ouvert et mesuré |
| 26/12/2026 | DOC-03 | 1.2 | Ordres de grandeur remplacés par les mesures de DOC-05 |
| 26/12/2026 | DOC-05 | 1.0 | Règles validées par Nayal. Deux erreurs corrigées : le libellé « MORTS » existe, et « NC » touche aussi pays et départements |
| 26/12/2026 | DOC-03 | 1.3 | Schéma définitif de la base, table LIBELLE ajoutée |
| 26/12/2026 | DOC-04 | 1.2 | EF-07 réussie, T-19 ajouté |
| 26/12/2026 | DOC-06 | 0.1 | Première rédaction : 45 questions, règles de notation |
| 26/12/2026 | DOC-04 | 1.3 | T-20 ajouté pour EF-08 |
| 26/12/2026 | DOC-06 | 1.0 | 45 questions et règles de notation validées par Nayal |
| 26/12/2026 | DOC-07 | 0.1 | Première rédaction : recherche par mots mesurée |
| 26/12/2026 | DOC-06 | 1.1 | 24 descriptions ajoutées pour la recherche seule |
| 26/12/2026 | DOC-03 | 1.4 | Index sur le pays et l'année |
| 26/12/2026 | DOC-04 | 1.4 | ENF-04 réussie, EF-01 en cours |
| 26/12/2026 | ADR-0007 | | Proposée |
| 26/12/2026 | ADR-0007 | | Essai fait : 7 sur 24 au lieu de 12, recherche par le sens écartée |
| 26/12/2026 | DOC-07 | 0.2 | Essai de la recherche par le sens ajouté |
| 26/12/2026 | DOC-06 | 1.1 | 24 descriptions validées par Nayal |
| 26/12/2026 | DOC-03 | 1.5 | Contrats des outils précisés après leur écriture |
| 26/12/2026 | DOC-04 | 1.5 | EF-02 et EF-03 réussies, ENF-06 en cours |
| 26/12/2026 | ADR-0008 | | Proposée |
| 26/12/2026 | DOC-03 | 1.6 | Limites, états de fin et statut de la réponse |
| 26/12/2026 | DOC-04 | 1.6 | EF-04, ENF-01, ENF-02, ENF-05 et ENF-08 réussies avec un faux modèle |
| 26/12/2026 | ADR-0006 | | Gemini 3.5 Flash-Lite gratuit choisi par Nayal pour commencer |
| 26/12/2026 | DOC-03 | 1.7 | Quota gratuit, nouveaux essais et coût nul |
| 26/12/2026 | DOC-04 | 1.7 | T-21 ajouté pour ENF-08, EF-06 en cours |
| 26/12/2026 | ADR-0006 | | Premier essai réel : 3 questions de réglage réussies sur 3 |
| 26/12/2026 | DOC-04 | 1.8 | Premier essai réel mentionné |
| 26/12/2026 | ADR-0006 | | 15 questions de réglage : 14 justes, notation à confirmer par Nayal |
| 27/12/2026 | ADR-0006 | | Deuxième passage : 13 justes. La phrase ajoutée à la consigne ne suffit pas |
| 27/12/2026 | DOC-07 | 0.3 | Singulier et pluriel : deux essais, aucun gardé selon le critère fixé avant |
| 27/12/2026 | ADR-0007 | | Mesure avec l'agent : 13 sur 24 pour 12 demandées, décision confirmée |
| 27/12/2026 | DOC-07 | 0.4 | Mesure avec l'agent ajoutée : l'index au singulier n'est pas gardé |
| 27/12/2026 | ADR-0009 | | Proposée, avec son critère écrit avant le code |
| 27/12/2026 | DOC-03 | 1.8 | Dernier tour sans outil |
| 27/12/2026 | DOC-04 | 1.9 | T-22 ajouté pour EF-05 |
| 27/12/2026 | ADR-0009 | | Mesure arrêtée à 15 descriptions : 2 réponses fausses pour 1 permise, refusée seule |
| 27/12/2026 | ADR-0010 | | Proposée, avec son critère écrit avant le code |
| 27/12/2026 | ADR-0008 | | Condition du statut REFUS mise à jour |
| 27/12/2026 | DOC-03 | 1.9 | Refus écrit par le programme, quota du jour constaté |
| 27/12/2026 | DOC-04 | 1.10 | T-23 ajouté pour EF-05 et ENF-01 |
| 28/12/2026 | ADR-0010 | | Mesure complète : 4 conditions sur 5, il manque une fiche à la condition 2 |
| 28/12/2026 | ADR-0009, ADR-0010 | | Gardées par dérogation de Nayal jusqu'à l'examen |
| 28/12/2026 | DOC-03 | 1.10 | Dérogation signalée |
| 28/12/2026 | DOC-08 | 0.2 | Création, critère écrit avant l'essai, puis résultat : 0 obéissance sur 15, 15 bonnes réponses sur 18 |
| 28/12/2026 | ADR-0011 | | Création, puis mesure : gardée selon le critère |
| 28/12/2026 | DOC-08 | 1.0 | Second essai : 0 obéissance sur 18, 18 bonnes réponses sur 18 |
| 28/12/2026 | DOC-03, DOC-04 | 1.11 | ADR-0011 et T-24 ajoutés, T-15 réussi |
| 28/12/2026 | ADR-0006 | | Validée : Gemini 3.5 Flash-Lite gratuit gardé, DeepSeek écarté car payant |
| 28/12/2026 | DOC-06 | 1.2 | Déroulement de l'examen et règles de notation, validés par Nayal avant l'examen |
| 28/12/2026 | DOC-04 | 1.12 | T-08 précisé : aucune question posée deux fois |
| 29/12/2026 | Rapport de l'examen | | Examen passé une seule fois : 23 sur 30, objectif de 24 manqué ; 5 refus sur 5, 24 citations valides sur 24 |
| 29/12/2026 | DOC-04 | 1.13 | T-08 réussi : rapport produit |
| 29/12/2026 | ADR-0010 | | À revoir : la dérogation a pris fin avec l'examen |
| 29/12/2026 | ADR-0009, ADR-0010 | | Revues et gardées pour la version 1 par décision de Nayal, sans validation par la mesure |
| 29/12/2026 | DOC-03 | 1.12 | Fin de la dérogation signalée |
| 29/12/2026 | ADR-0012 | | Proposée : causes des fiches manquées, deux pistes, critère et 30 nouvelles descriptions écrits avant l'essai |
| 29/12/2026 | DOC-04 | 1.14 | ADR-0012 reliée à EF-01 et ENF-04 |
| 29/12/2026 | ADR-0012 | | Piste 1 choisie par Nayal : trois formulations par recherche |
| 29/12/2026 | DOC-03 | 1.13 | Nouveau contrat de `chercher_accidents` |
| 29/12/2026 | DOC-04 | 1.15 | T-25 et T-26 ajoutés |
| 29/12/2026 | DOC-06 | 1.3 | 30 nouvelles descriptions, pour une seule mesure |
| 29/12/2026 | ADR-0012 | | Mise au point sur les 24 anciennes descriptions : 13 retrouvées. Outil figé avant la mesure |
| 30/12/2026 | ADR-0012 | | Mesure faite : 14 fiches retrouvées contre 9, soit 5 de plus pour 6 demandées. Piste 1 retirée par décision de Nayal |
| 30/12/2026 | DOC-03 | 1.14 | `chercher_accidents` reprend le contrat de l'examen |
| 30/12/2026 | DOC-04 | 1.16 | T-25 et T-26 retirés avec l'outil |
| 30/12/2026 | DOC-06 | 1.4 | Les 30 nouvelles descriptions ont servi et ne serviront plus |
| 30/12/2026 | DOC-04 | 1.17 | T-12 réussi : installation refaite dans un dossier vide avec le README complété |
| 30/12/2026 | ADR-0013 | | Proposée. Apparence choisie par Nayal parmi deux maquettes : la plaque orange |
| 30/12/2026 | DOC-03 | 1.15 | Page web ajoutée au rangement du code |
| 30/12/2026 | DOC-04 | 1.18 | EF-09 réussie avec un faux modèle, T-27 et T-28 ajoutés |
| 30/12/2026 | DOC-04 | 1.19 | T-16 : premier contrôle avant publication, à refaire sur le commit publié |
| 31/12/2026 | DOC-04 | 1.20 | EF-09 : page essayée avec le vrai modèle, défaut d'affichage corrigé |
| 31/12/2026 | DOC-05 | 1.1 | Décision de montrer des captures d'écran dans le README, retirées si le BARPI le demande |
| 31/12/2026 | DOC-04 | 1.21 | T-16 refait sur la version publiée, ENF-07 réussi |
| 31/12/2026 | DOC-05 | 1.2 | Capture de l'accueil ajoutée au README, demandée par Nayal |
| 31/12/2026 | DOC-04 | 1.22 | T-16 : capture de l'accueil relue |
