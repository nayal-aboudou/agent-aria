# Matrice de traçabilité

`DOC-04` · Version 1.22 · État : ajout à valider · 31/12/2026

Elle répond à deux questions : « pourquoi ce morceau existe-t-il ? » et « comment sait-on que cette exigence est tenue ? ».
État possible : à faire, en cours, réussi, échoué.

| Exigence | Composants | Décisions | Preuve attendue | Étape | État |
|---|---|---|---|---|---|
| EF-01 | C3, C4 | ADR-0002, ADR-0004, ADR-0007, ADR-0011, ADR-0012 | T-01 : la bonne fiche est dans les 10 premiers résultats ; T-24 : le pluriel ou le singulier d'un mot absent est signalé | 3 | en cours |
| EF-02 | C3, C4 | ADR-0004 | T-02 : fiche connue lue, fiche absente signalée | 4 | réussi |
| EF-03 | C3, C4 | ADR-0002, ADR-0004 | T-03 : comptages égaux à ceux d'un calcul indépendant | 4 | réussi |
| EF-04 | C5, C7 | ADR-0005, ADR-0008 | T-04 : réponse sans numéro refusée quand un accident est utilisé | 5 | réussi |
| EF-05 | C5, C7 | ADR-0005, ADR-0008, ADR-0009, ADR-0010 | T-05 : questions sans réponse refusées ; T-22 : au dernier tour, aucun outil et une réponse obligatoire ; T-23 : refus écrit par le programme, absence non prouvée bloquée | 5 et 6 | en cours |
| EF-06 | C5, C6 | ADR-0003, ADR-0006 | T-06 : outils attendus appelés selon le type de question | 5 | en cours |
| EF-07 | C1, C2 | ADR-0001 | T-07 : deux exécutions donnent la même base ; T-18 : téléchargement coupé ou modifié refusé ; T-19 : la base est égale au fichier officiel | 1 | réussi |
| EF-08 | C9 | ADR-0006 | T-08 : rapport produit, pannes comptées à part, aucune question posée deux fois ; T-20 : les 45 questions sont justes selon la base | 2 et 6 | réussi |
| EF-09 | C3, C10 | ADR-0013 | T-09 : question posée depuis la page ; T-27 : accidents du jour choisis par la règle affichée ; T-28 : demande d'un autre site refusée, aucun autre fichier servi | 7 | réussi |
| ENF-01 | C5, C7 | ADR-0005, ADR-0008, ADR-0010 | T-10 : numéro inventé et numéro non consulté bloqués | 5 | réussi |
| ENF-02 | C2, C8 | ADR-0003 | T-11 : toute ligne du journal contient les quatre versions | 5 | réussi |
| ENF-03 | C1, C10 | ADR-0001, ADR-0002 | T-12 : installation dans un dossier vide avec le README seul | 7 | réussi |
| ENF-04 | C3 | ADR-0002, ADR-0007, ADR-0012 | T-13 : durée mesurée sur les questions de réglage | 3 | réussi |
| ENF-05 | C6, C7 | ADR-0003, ADR-0006, ADR-0009 | T-14 : arrêt au plafond avec un faux modèle | 5 | réussi |
| ENF-06 | C2, C4, C10 | ADR-0002, ADR-0004, ADR-0013 | T-15 : écriture refusée, requête piégée neutralisée, fiche piégée sans effet | 4 et 5 | réussi |
| ENF-07 | C1, C10 | ADR-0001, ADR-0013 | T-16 : aucune donnée suivie par Git, BARPI cité dans le README | 7 | réussi |
| ENF-08 | C6 | ADR-0003, ADR-0006 | T-17 : les tests de la boucle passent avec un faux modèle ; T-21 : le client Gemini passe avec un faux serveur, sans changer la boucle | 5 | réussi |

« Réussi » pour EF-04, EF-09, ENF-01, ENF-02, ENF-05 et ENF-08 veut dire : avec un faux modèle. Ces garanties viennent du programme, pas du modèle.
La page a aussi été essayée le 31/12/2026 avec le vrai modèle : ses quatre exemples et deux questions tapées à la main. Quatre réponses et deux
refus, en 3 à 17 secondes. Chaque réponse a été comparée aux fiches citées, ou recomptée dans la base. Les chiffres sont exacts, mais la réponse
sur les silos ajoute deux détails absents de ses fiches (une auto-inflammation, des équipements bien entretenus). Le programme contrôle les
sources, pas le sens : la page le dit maintenant. L'essai a aussi montré un défaut d'affichage des citations, corrigé et couvert par un test.
T-25 et T-26 vérifiaient l'outil essayé dans ADR-0012. Ils ont été retirés avec lui le 30/12/2026, et leurs numéros ne seront pas réutilisés.
T-12 a été fait le 30/12/2026 sur le PC de Nayal, depuis un clone neuf : base identique à l'originale, 315 tests réussis, une question posée au vrai
modèle. Il manque l'essai par une autre personne, possible quand le dépôt sera public.
T-16 a été fait une première fois le 30/12/2026, sur les 25 commits et les 76 fichiers déjà envoyés : aucun fichier de données, aucune clé, aucune
adresse personnelle. Les extraits d'ARIA recopiés dans le dépôt font environ 150 mots, et le plus long 18 mots. Ce contrôle a été refait le
31/12/2026 sur 3fa4de6, après sa publication : 26 commits, 82 fichiers, même résultat. Les quatre captures du README ont ensuite été relues une par
une : aucune donnée personnelle, une seule fiche résumée (ARIA 19228), sept titres de fiches sur l'accueil, BARPI cité.
Trois questions de réglage ont aussi réussi avec le vrai modèle (ADR-0006), ce qui ne suffit pas pour valider EF-06.
