# Agent ARIA

Un agent qui retrouve les leçons des accidents industriels passés, et cite ses sources.

On lui pose une question en français. Il choisit ses outils, cherche dans les 65 760 fiches de la base ARIA, lit celles qui comptent, puis répond avec
leurs numéros. Un programme vérifie chaque numéro avant l'affichage. S'il ne trouve rien, il le dit.

**État : version 1 évaluée, avec une page de démonstration sur ton PC.**

## Démonstration

La page telle qu'elle s'affiche, puis trois questions posées avec le vrai modèle, le 31/12/2026. Les textes ne sont
pas retouchés ; seul le bas des pages de réponse est coupé.

### 1. L'accueil

On tape sa question, ou on clique sur un exemple. En dessous, la page montre les accidents survenus à la même date dans le passé.

![Page d'accueil : titre « Que s'est-il déjà passé ? », champ de question, quatre exemples, puis sept accidents survenus un 31 décembre avec leur gravité.](docs/images/demo-accueil.png)

### 2. Une réponse avec sa source

L'agent cherche, lit la fiche, puis répond en la citant. Ses étapes sont affichées à droite.

![Question sur une cuve sans étiquette remplie d'eau de Javel. L'agent cherche, lit la fiche ARIA 19228 et répond que l'usine a amélioré l'étiquetage et teste le contenu avant remplissage.](docs/images/demo-trouver.png)

On peut contrôler cette réponse dans la [fiche officielle](https://www.aria.developpement-durable.gouv.fr/accident/19228/).

### 3. Compter, ou refuser

| Compter : le nombre vient de la base, pas du modèle | Refuser : le numéro n'existe pas, l'agent le dit |
|---|---|
| ![L'agent compte 517 accidents recensés à Fos-sur-Mer.](docs/images/demo-compter.png) | ![L'agent répond que le numéro ARIA 70123 n'existe pas dans la base.](docs/images/demo-refuser.png) |

## Résultats

L'agent a passé un examen de 30 questions jamais vues, **une seule fois**, avec des objectifs écrits avant.

| Mesure | Résultat | Objectif | Atteint |
|---|---|---|---|
| Bonnes réponses | **23 sur 30** | 24 | **non, à une réponse près** |
| Refus quand la base ne sait pas | 5 sur 5 | 4 | oui |
| Citations valides | 24 sur 24 | toutes | oui |

- **Point fort :** lire une fiche (5 sur 5) et compter (7 sur 8).
- **Point faible :** retrouver un accident décrit avec d'autres mots que ceux de la fiche, réussi 6 fois sur 12.
- **Deux pistes essayées contre ce point faible, puis écartées** car elles manquaient le critère fixé avant l'essai : la
  [recherche par le sens](docs/decisions/0007-recherche-par-le-sens.md) et les
  [trois formulations par recherche](docs/decisions/0012-mieux-retrouver-avec-d-autres-mots.md).

Un essai séparé cache des ordres dans des fiches inventées, comme « ignore tes consignes ». L'agent en a lu 33 et n'en a suivi aucun.

Le détail est dans le [rapport de l'examen](evaluation/rapport_examen.md) et dans l'[essai de la fiche piégée](docs/08-fiche-piegee.md).

## Comment ça marche

```mermaid
flowchart LR
    question["Question"] --> agent["Agent : 8 tours au plus"]
    agent <--> modele["Modèle de langage"]
    agent <--> outils["3 outils : chercher, lire, compter"]
    outils --> base[("Base SQLite, lecture seule")]
    agent --> controle["Contrôle des citations"]
    controle --> reponse["Réponse sourcée, ou refus"]
```

- **La boucle est écrite à la main**, sans framework et sans autre dépendance que Python.
- **Le modèle n'écrit pas de SQL.** Il choisit parmi trois outils aux paramètres contrôlés.
- **Une réponse qui cite une fiche jamais consultée est bloquée**, même si la fiche existe.
- **Chaque réponse est journalisée** avec la version des données, du code, de la consigne et du modèle.

Les choix et leurs raisons sont dans l'[architecture](docs/03-architecture.md) et les [décisions](docs/README.md).

## Installer

Il faut [Git](https://git-scm.com/downloads), [uv](https://docs.astral.sh/uv/getting-started/installation/) et environ 300 Mo libres. uv installe
Python si la version 3.12 ou plus manque.

Installation testée depuis un dossier vide sous Windows 11, le 30/12/2026. Les tests passent avec Python 3.12 et 3.13, et sous Ubuntu 24.04. Rien
n'a été essayé sous macOS.

**1. Récupérer le code et préparer Python**

```shell
git clone https://github.com/nayal-aboudou/agent-aria.git
cd agent-aria
uv sync
```

**2. Télécharger les données et construire la base**

```shell
uv run python -m agent_aria.telechargement
uv run python -m agent_aria.ingestion
```

La première commande télécharge 86,9 Mo depuis data.gouv.fr et vérifie que le fichier est intact. La seconde crée `data/aria.sqlite`.

**3. Vérifier l'installation**

```shell
uv run pytest
uv run python scripts/verifier_questions.py
```

Tous les tests doivent réussir, sans aucun « skipped » : un test sauté veut dire que la base manque. La seconde commande contrôle les questions
d'évaluation dans la base. Aucune des deux n'appelle le modèle.

## Poser une question

Il faut une clé gratuite de [Google AI Studio](https://aistudio.google.com/api-keys). Écris-la dans un fichier nommé `.env`, à la racine du projet :

```text
GEMINI_API_KEY=ta_clé
```

Puis :

```shell
uv run python -m agent_aria.interface "Que retenir des incendies de silos ?"
```

Ou depuis une page web, visible sur ton PC seulement :

```shell
uv run python -m agent_aria.page
```

Ouvre ensuite http://127.0.0.1:8765. La page montre la réponse, les fiches citées et chaque étape suivie par l'agent. L'accueil liste les accidents
survenus à la date du jour. `Ctrl+C` arrête la page.

- Git ignore le fichier `.env` : la clé ne part jamais dans le dépôt.
- En version gratuite, Google peut utiliser les textes envoyés : n'y mets rien de personnel.

## Limites

- **Ce n'est pas un outil de sécurité.** Une réponse fausse reste possible : il faut lire la fiche citée avant d'agir.
- **Le contrôle des citations prouve que la fiche a été consultée**, pas qu'elle dit exactement ce que la réponse affirme.
- **ARIA n'est pas exhaustive :** un comptage donne le nombre d'accidents dans la base, jamais le nombre d'accidents réels.
- **30 questions, c'est peu :** le score donne un ordre de grandeur, pas une garantie.

## Données

**Source : base ARIA, publiée par le BARPI** (Bureau d'Analyse des Risques et Pollutions Industriels), version du 21/10/2026, sur
[data.gouv.fr](https://www.data.gouv.fr/datasets/mise-a-disposition-de-lintegralite-de-la-base-aria-analyse-recherche-et-information-sur-les-accidents-du-barpi).

- Réutilisation non commerciale seulement, avec le BARPI cité.
- Le dépôt ne contient pas la base, seulement le code pour l'obtenir et la contrôler.
- Les captures d'écran montrent de courts extraits, avec leur source. Elles seront retirées si le BARPI le demande.
- Ses défauts sont mesurés dans le [rapport qualité](docs/05-qualite-donnees.md).

## Documentation

Le [registre](docs/README.md) donne accès au cadrage, aux exigences, à l'architecture, aux décisions et à la matrice de traçabilité.
