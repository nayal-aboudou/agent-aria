# Rapport qualité des données

`DOC-05` · Version 1.2 · État : ajout à valider · 31/12/2026

Tous les chiffres sont **[constaté]**, sauf mention contraire. Pour les refaire : `uv run python scripts/profil_donnees.py`. Les
mesures marquées (*) ont été faites à part, une seule fois.

## 1. Le fichier

| Point | Mesure |
|---|---|
| Intégrité | taille et SHA-1 égaux à ceux publiés par data.gouv.fr |
| Lignes | 65 762 annoncées dans le fichier, 65 762 lues, **0 cassée** |
| Colonnes | 19 sur toutes les lignes |
| Encodage | Windows-1252, pas UTF-8 |
| Début du fichier | 7 lignes de présentation avant l'en-tête |

L'aperçu de data.gouv.fr échoue probablement à cause de ces 7 lignes [supposé] : les données elles-mêmes sont régulières.

## 2. Ce qui est fiable

- **Dates** : aucune impossible, du 31/08/1794 au 09/08/2026.
- **Numéros ARIA** : 65 760 distincts. Seul le 64720 apparaît 3 fois : 2 lignes identiques, et 1 qui ne diffère que par son adresse web (*).
- **Titre et texte** : jamais vides.
- **Pays** : 58 815 fiches en France, 6 947 à l'étranger ou inconnues. Le département « 00 » correspond à ces 6 947 fiches.

## 3. Ce qui peut tromper

| Défaut | Mesure | Risque pour l'agent |
|---|---|---|
| Causes profondes vides | 55,6 % des fiches | dire « aucune cause » au lieu de « cause non renseignée » |
| Causes remplies de façon inégale (*) | 62 % dans les années 2000, 25 % depuis 2020 | conclure que les causes d'accident baissent |
| Équipements et perturbations vides | 43,1 % et 44,0 % | même erreur |
| Échelle européenne à zéro partout | 28 112 fiches | on ne sait pas si zéro veut dire « rien » ou « non renseigné » |
| Nombre de morts absent | un libellé « MORTS » dans 3 123 fiches, sans nombre | on compte les accidents mortels, jamais les victimes |
| Recensement inégal dans le temps | 1 661 fiches avant 1988, recensement organisé depuis 1992 [lu] | conclure que les accidents augmentent |
| « NC » à la place d'un lieu | 1 391 communes, 253 départements, 56 pays | compter « NC » comme un lieu |
| Valeurs en français et en anglais | « Incendie,Fire », et l'ordre des deux langues varie | compter deux fois le même événement |
| Virgule aussi présente dans les libellés | « matières dangereuses , polluantes » | mal découper la liste |
| Caractères perdus | « d?un » : 881 cas, 724 fiches | texte abîmé à l'affichage |
| Textes identiques | 526 fiches, souvent d'une phrase | plusieurs résultats qui se ressemblent |

**Le fichier le dit lui-même :** il n'est pas exhaustif. Un comptage donne le nombre d'accidents **dans ARIA**, jamais le nombre d'accidents réels.

## 4. Effet sur la recherche

Essais faits sur une petite table FTS5 (*) :

- « d?un réservoir » reste trouvé avec « réservoir » : le « ? » sépare les mots comme une apostrophe.
- « manœuvre » ne trouve rien, car le fichier écrit « manoeuvre » (1 021 fois). Il faut remplacer « œ » par « oe » dans la question.
- 13 fois, le mot est coupé en « man?uvre » et restera introuvable par ce mot.

## 5. Règles de chargement, validées le 26/12/2026

| # | Règle | Raison |
|---|---|---|
| R1 | Charger 65 760 fiches et ranger les 2 lignes en trop du 64720 dans REJET | rien ne disparaît sans trace |
| R2 | Garder les textes tels quels, y compris les « ? » | on ne corrige jamais une source en silence |
| R3 | Un champ vide s'affiche « non renseigné » | un vide n'est pas un « non » |
| R4 | `compter` donne aussi le nombre de fiches où le champ est vide | la réponse reste honnête |
| R5 | « NC » et département « 00 » deviennent « inconnu » et « hors France ou inconnu » | ce ne sont pas des lieux |
| R6 | Compter seulement avec les libellés français d'une liste fermée | évite les doublons et les mauvais découpages |
| R7 | L'agent ne déduit jamais un nombre de morts de l'échelle | cette information n'existe que dans le texte |

R1, R2, R5 et R6 sont appliquées par le chargement. R3, R4 et R7 concernent les outils et l'agent : étapes 4 et 5.

La base garde un vide (NULL) pour « non renseigné » et pour les lieux inconnus. La date passe de `2022/06/20` à `2022-06-20`. Tout le reste
est identique au fichier.

### Résultat du chargement

| Contrôle | Résultat |
|---|---|
| Lignes | 65 762 lues = 65 760 chargées + 2 rejetées |
| Deux chargements complets | bases identiques octet par octet, 180 Mo |
| Relecture indépendante du fichier (T-19) | aucune valeur différente sur 65 760 fiches |
| Libellés | toutes les valeurs reconnues : 27 événements, 15 types, 23 causes, 49 conséquences |
| Sens de « MORTS » | les 3 123 fiches ont un indice humain H d'au moins 2, jamais 0 ni 1 (*) |

## 6. Conditions d'utilisation

Deux textes officiels ne disent pas la même chose :

- **La page data.gouv.fr** autorise la réutilisation non commerciale, avec le BARPI cité.
- **L'en-tête du fichier** interdit toute modification ou incorporation dans un autre support sans l'accord préalable du BARPI.

**Conséquence proposée :** on continue en local, le dépôt ne contient aucune donnée, et on demande l'accord écrit du BARPI avant de mettre
une démonstration en ligne (étape 7). Adresse donnée dans le fichier : barpi@developpement-durable.gouv.fr.

**Décision de Nayal, le 31/12/2026 :** le README montre quatre captures d'écran de la page, avec la source. La demande d'accord est partie au
BARPI le 30/12/2026, sans réponse à ce jour. La base n'est pas publiée, et aucune version en ligne n'est ouverte. Si le BARPI le demande, les
captures sont retirées.
