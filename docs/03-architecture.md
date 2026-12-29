# Architecture

`DOC-03` · Version 1.13 · État : ajout à valider · 29/12/2026

L'ordre des parties est celui d'un entretien de system design : besoins, ordres de grandeur, vue d'ensemble, données,
contrats, zoom sur le cœur, pannes, passage à l'échelle.

Niveau de preuve : **[constaté]** vérifié sur le PC ou en ligne, **[lu]** annoncé par une source, **[supposé]** estimation à remplacer
par une mesure.

## 1. Besoins qui dictent l'architecture

Les exigences complètes sont dans [DOC-02](02-exigences.md). Trois d'entre elles décident de presque tout :

- **ENF-01, citations toujours vraies.** On ne fait pas confiance au modèle : un programme vérifie.
- **EF-06, l'agent choisit ses outils.** Il faut une boucle, donc des limites et un journal.
- **ENF-02, traçabilité.** Toute réponse doit pouvoir être expliquée après coup.

## 2. Ordres de grandeur

| Grandeur | Valeur | Preuve |
|---|---|---|
| Fichier source | 86,9 Mo | [constaté] taille annoncée par le serveur |
| Fiches | 65 760 | [constaté] [DOC-05](05-qualite-donnees.md) |
| Texte d'une fiche | 418 caractères en médiane, 5 960 au maximum | [constaté] |
| Tout le fichier en tokens | environ 25 millions, dont 12 pour les textes seuls | [supposé] 3,5 caractères par token |
| Base SQLite avec index | 180 Mo | [constaté] |
| Utilisateurs | 1 à la fois | choix de la version 1 |

**Ce qu'on en tire :** même réduite à ses textes, la base est environ 12 fois trop grande pour une fenêtre d'un million de tokens. On ne peut pas « tout donner au
modèle » : il faut chercher d'abord, puis lui donner quelques fiches. À l'inverse, 180 Mo tiennent largement sur un PC : aucun
serveur de base de données n'est nécessaire.

## 3. Vue d'ensemble

Trois circuits séparés, qui ne partagent que la base et le journal :

1. **Préparation** : lancée rarement, transforme le fichier officiel en base.
2. **Réponse** : une question entre, une réponse sourcée sort.
3. **Évaluation** : rejoue les questions de test en passant par le même agent que l'utilisateur.

```mermaid
flowchart TB
    source["data.gouv.fr : fichier ARIA officiel"]
    modele["Modèle de langage"]
    user["Utilisateur"]

    subgraph prep["1. Préparation"]
        ingestion["C1 Ingestion"]
    end

    subgraph rep["2. Réponse"]
        interface["C10 Interface"]
        agent["C5 Agent : la boucle"]
        client["C6 Client du modèle"]
        gardes["C7 Garde-fous"]
        outils["C4 Outils"]
        recherche["C3 Recherche"]
    end

    subgraph eval["3. Évaluation"]
        evaluation["C9 Évaluation"]
    end

    base[("C2 Base SQLite")]
    journal[("C8 Journal")]

    source --> ingestion --> base
    user --> interface --> agent
    agent --> client --> modele
    agent --> outils --> recherche --> base
    agent --> gardes
    agent --> journal
    evaluation --> agent
    evaluation --> journal
```

## 4. Composants

| ID | Composant | Responsabilité | Ne fait pas |
|---|---|---|---|
| C1 | Ingestion | télécharge, calcule l'empreinte, contrôle, charge | corriger une donnée en silence |
| C2 | Base SQLite | stocke les fiches, l'index plein texte et la provenance | connaître l'agent |
| C3 | Recherche | seul endroit qui contient du SQL | parler au modèle |
| C4 | Outils | trois fonctions aux paramètres contrôlés | exécuter du SQL reçu du modèle |
| C5 | Agent | la boucle : modèle, outil, résultat, puis encore. Écrit le texte des refus | connaître le fournisseur du modèle |
| C6 | Client du modèle | traduit vers l'API choisie, compte tokens et coût | décider quoi que ce soit |
| C7 | Garde-fous | vérifie les citations, applique les limites | réécrire la réponse |
| C8 | Journal | une ligne par question, avec toutes les versions | être modifié après coup |
| C9 | Évaluation | rejoue les questions, note, produit le rapport | appeler une copie de l'agent |
| C10 | Interface | ligne de commande, puis page web | contenir de la logique |

**Règle de dépendance :** les flèches vont de l'extérieur vers le cœur. C5 ne connaît que deux interfaces, « un modèle » et « des
outils ». On peut donc le tester avec un faux modèle, sans réseau et sans rien payer.

## 5. Données

Schéma fixé avec les règles de chargement de [DOC-05](05-qualite-donnees.md).

```mermaid
erDiagram
    INGESTION ||--o{ ACCIDENT : charge
    INGESTION ||--o{ REJET : ecarte
    ACCIDENT ||--o{ LIBELLE : porte
    ACCIDENT ||--|| ACCIDENT_FTS : indexe
    INGESTION {
        string version_source
        string url
        string sha256
        int lignes_lues
        int lignes_chargees
        int lignes_rejetees
    }
    ACCIDENT {
        int numero_aria PK
        int ligne_source
        string date
        int annee
        string pays
        string titre
        string causes
        string contenu
        string autres "13 colonnes du fichier"
    }
    LIBELLE {
        string champ PK
        string libelle PK
        int numero_aria PK
    }
    REJET {
        int ligne_source PK
        string raison
        string texte_brut
    }
    ACCIDENT_FTS {
        string titre
        string matieres
        string contenu
    }
```

- **Aucune perte silencieuse :** lignes lues = chargées + rejetées, sinon l'ingestion échoue.
- **Retour à la source :** chaque fiche garde le numéro de sa ligne dans le fichier d'origine.
- **Une base, une ingestion :** la table INGESTION n'a qu'une ligne. La base ne contient pas l'heure, donc deux chargements donnent le même fichier.
- **Index sur le pays et l'année** : sans lui, filtrer un pays rare dépasse 200 ms ([DOC-07](07-recherche.md)).
- **LIBELLE sert à compter :** une ligne par événement, type, cause ou conséquence, en français seulement.
- **Fichier brut jamais modifié.** Une nouvelle version d'ARIA donne une nouvelle base, on ne met pas l'ancienne à jour.

## 6. Contrats des outils

| Outil | Entrée | Sortie | Limites |
|---|---|---|---|
| `chercher_accidents` | la situation écrite de trois façons (150 caractères au plus chacune), et au choix : années, pays | numéro, titre, date, lieu, extrait | 5 fiches par formulation, 15 au plus sans doublon, extraits courts |
| `lire_fiche` | numéro ARIA | fiche complète, ou « introuvable » | texte très long coupé, avec la mention « coupé » |
| `compter` | filtres, et regroupement choisi dans une liste fermée | total, détail par groupe, et fiches où le champ est vide | aucune colonne hors liste, 30 groupes au plus |

Une erreur d'outil revient au modèle sous forme de message clair, pour qu'il puisse corriger sa demande. Elle n'arrête pas l'agent.
Si un mot cherché n'est dans aucune fiche mais que son pluriel ou son singulier existe, l'outil le dit ([ADR-0011](decisions/0011-autre-nombre-signale.md)).

**Trois formulations, à l'essai** ([ADR-0012](decisions/0012-mieux-retrouver-avec-d-autres-mots.md)) : les mots de l'utilisateur, ceux d'un rapport
technique, puis le lieu et le produit. Le programme les cherche séparément et alterne les résultats, pour qu'aucune n'écrase les autres.

**Filtres de `compter` :** années, pays, département, commune, type d'accident, type d'événement, cause, conséquence.

Choix faits en écrivant les outils :

- **Le vide est toujours annoncé.** Exemple pour 2020 à 2025 : 10 505 accidents, dont 2 698 avec une cause renseignée et 7 807 sans.
- **Lieu absent de la base :** l'outil le dit et propose des noms qui ressemblent. Il ne devine jamais à la place de l'utilisateur.
- **Deux orthographes, une commune :** 11 communes sont écrites de deux façons, comme « SAINT LOUIS » et « SAINT-LOUIS ». `compter` les additionne.
- **Même nom, plusieurs communes :** Saint-Louis existe dans quatre départements. Le détail est donné avec le total.
- **Réponse en JSON :** le texte d'une fiche reste entre guillemets. Il ne peut pas se faire passer pour un message du programme.
- **Numéros vus :** chaque réponse liste à part les fiches montrées au modèle. Le garde-fou C7 s'en servira.

**Hors de portée :** compter selon un mot du texte, par exemple « combien d'accidents parlent de lithium ». Un mot cité n'est pas une cause :
le nombre aurait l'air exact et serait trompeur. L'agent devra le dire.

## 7. Zoom : la boucle de l'agent

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant A as Agent
    participant M as Modèle
    participant O as Outils
    participant G as Garde-fous
    participant J as Journal
    U->>A: question
    loop jusqu'à la réponse, 8 tours au plus
        A->>M: question, historique et outils
        M-->>A: appel d'outil ou réponse
        opt appel d'outil
            A->>O: paramètres contrôlés
            O-->>A: résultat
            A->>J: appel, durée, résultat
        end
    end
    A->>G: réponse et numéros consultés
    alt citations valides
        G-->>A: accepté
    else citation inconnue
        G-->>A: refusé, une seule correction demandée
    end
    A->>J: réponse, versions, tokens, coût
    A-->>U: réponse sourcée ou refus
```

Le contrôle des citations tient en une règle : **numéros cités ⊆ numéros renvoyés par les outils pendant cette question**. Un
numéro réel mais jamais consulté est donc refusé aussi, car le modèle l'aurait cité de mémoire.

**Ce que ce contrôle ne garantit pas :** que la fiche citée dise bien ce que la réponse affirme. C'est l'examen de l'étape 6 qui le mesure.

La réponse commence par un statut, `SOURCES`, `COMPTAGE` ou `REFUS`, que les garde-fous contrôlent ([ADR-0008](decisions/0008-statut-de-la-reponse.md)).

Au dernier tour, les outils sont interdits : l'agent répond avec ce qu'il a vu, ou dit qu'il n'a pas trouvé
([ADR-0009](decisions/0009-reponse-au-dernier-tour.md)). Le texte d'un refus est écrit par le programme, à partir des appels d'outils : il
n'affirme une absence que si un outil l'a vérifiée ([ADR-0010](decisions/0010-refus-ecrit-par-le-programme.md)). Les deux sont gardés
pour la version 1 par décision de Nayal, même si l'examen a manqué son seuil d'une réponse : 23 sur 30 pour 24 demandées.

L'historique ne fait que s'allonger : une correction s'ajoute à la suite, on ne réécrit jamais un message passé.

**Limites par défaut, réglables :**

| Limite | Valeur | Pourquoi |
|---|---|---|
| Tours par question | 8, dont le dernier sans outil | évite de tourner en rond |
| Coût par question | 0,25 $ | environ deux fois l'estimation la plus chère d'ADR-0006 [supposé] |
| Coût total du journal | 5 $ | arrête tout, même après un redémarrage |
| Durée par question | 120 secondes | l'utilisateur attend |

Avec la version gratuite de Gemini, le coût vaut 0 : seuls les tours et la durée arrêtent l'agent. Si la facturation est activée un jour, il
faut écrire les prix dans `modele_gemini.py`, sinon les plafonds de coût ne servent à rien.

Elles sont vérifiées avant chaque appel au modèle. Le coût d'un appel n'est connu qu'après : le plafond peut donc être dépassé d'un appel, jamais de deux.

**Une question finit toujours dans un de ces états :** acceptée, bloquée, limite atteinte, refus du fournisseur, panne ou erreur interne. Le refus du
fournisseur est prévu, car des questions sur des explosions ou des toxiques peuvent déclencher ses filtres. [supposé]

## 8. Ce qui peut casser

| Panne | Détection | Réaction |
|---|---|---|
| Fichier source changé ou abîmé | empreinte SHA-256 différente | l'ingestion s'arrête |
| Ligne CSV mal formée | nombre de colonnes | rangée dans REJET avec sa raison |
| Caractères spéciaux dans la recherche | test dédié | la requête est neutralisée avant l'index |
| Aucun résultat | liste vide | l'agent reformule, puis refuse |
| L'agent tourne en rond | dernier tour atteint | outils interdits, réponse obligatoire |
| Plafond de coût ou de durée atteint | contrôle avant chaque appel | arrêt et message honnête |
| Modèle indisponible ou trop lent | erreur ou délai dépassé | trois nouveaux essais au plus en 60 secondes, puis échec enregistré à part |
| Quota gratuit du jour épuisé, 500 appels | code `quota_exceeded`, ou « per day » dans le message | aucun nouvel essai, panne enregistrée à part |
| Numéro ARIA inventé | garde-fou C7 | une correction, puis réponse bloquée |
| « La base ne contient pas… » sans preuve | garde-fou C7 | une correction, puis réponse bloquée |
| Consigne cachée dans une fiche | test avec une fiche piégée | le texte des fiches est présenté comme une donnée, et les outils ne savent que lire |

Pendant l'évaluation, une panne technique n'est **jamais** comptée comme une mauvaise réponse : elle est rangée à part et rejouée.

## 9. Traçabilité d'une réponse

Chaque ligne du journal contient : identifiant, heure, question, **version de la base et empreinte du fichier source**, commit
du code, version de la consigne, modèle, liste des appels d'outils, réponse, numéros cités, verdict des garde-fous, tokens, coût et durée.

Le journal est un fichier JSON Lines dans `data/`, jamais envoyé sur Git, car il contient des extraits de fiches.

On peut donc remonter le fil : réponse → numéro ARIA → fiche → ligne du fichier officiel → page data.gouv.fr.

## 10. Et avec 1 000 utilisateurs ?

Rien de ce tableau n'est construit dans la version 1. On ne change que si le signal apparaît.

| Signal mesuré | Changement |
|---|---|
| Plusieurs personnes à la fois | API sans état, SQLite toujours en lecture seule |
| Recherche au-dessus de 200 ms ou écritures fréquentes | PostgreSQL ou un moteur de recherche dédié |
| Synonymes manqués (« entrepôt » et « dépôt ») | recherche par le sens en plus du plein texte, fusion des deux listes |
| Questions répétées | cache des réponses, vidé à chaque nouvelle version d'ARIA |
| Limite d'appels du fournisseur atteinte | file d'attente et quota par utilisateur |

Le goulot d'étranglement probable est **le modèle, pas la base** : plusieurs appels de quelques secondes par question, contre
quelques millisecondes de recherche. [supposé, à mesurer aux étapes 3 et 5]

## 11. Rangement du code

```text
agent-aria/
  docs/            documents numérotés, registre, décisions
  scripts/         contrôle de la traçabilité
  sources/         fiche du fichier officiel attendu, liste fermée des libellés
  src/agent_aria/  téléchargement, ingestion, recherche, outils, modele, modele_gemini, consigne, agent, garde_fous, journal, evaluation, interface
  tests/           un fichier par composant
  evaluation/      15 questions de réglage, 30 questions d'examen, rapports
  data/            fichier brut et base (jamais dans Git)
```
