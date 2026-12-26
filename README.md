# Agent ARIA

Un agent qui retrouve les leçons des accidents industriels passés, et cite ses sources.

**Projet en cours.** La base et la boucle de l'agent sont prêtes. Un vrai modèle est branché et trois questions de réglage ont été essayées : aucun résultat n'est annoncé avant l'examen de l'étape 6.

| Étape | État |
|---|---|
| Cadrage, architecture, décisions | fait |
| Données : téléchargement contrôlé et base SQLite | fait |
| Questions de test : 15 de réglage, 30 d'examen | fait |
| Recherche par mots, mesurée dans le [rapport](docs/07-recherche.md) | fait |
| Trois outils pour l'agent : chercher, lire une fiche, compter | fait |
| Boucle de l'agent, garde-fous et journal, testés avec un faux modèle | fait |
| Agent avec un vrai modèle, examen, démonstration | à faire |

## Lancer

Il faut Python 3.12 ou plus, et [uv](https://docs.astral.sh/uv/).

```shell
uv sync
uv run python -m agent_aria.telechargement   # 86,9 Mo depuis data.gouv.fr
uv run python -m agent_aria.ingestion        # construit data/aria.sqlite, environ 30 secondes
uv run pytest
uv run python scripts/verifier_questions.py   # contrôle les 45 questions dans la base
```

Pour poser une question, il faut une clé gratuite de [Google AI Studio](https://aistudio.google.com/api-keys), écrite dans un fichier `.env` à la
racine : `GEMINI_API_KEY=...`. Git ignore ce fichier. En version gratuite, Google peut utiliser les textes envoyés : n'y mets rien de personnel.

```shell
uv run python -m agent_aria.interface "Que retenir des incendies de silos ?"
```

## Données

**Source : base ARIA, publiée par le BARPI** (Bureau d'Analyse des Risques et Pollutions Industriels), version du 21/10/2026, sur
[data.gouv.fr](https://www.data.gouv.fr/datasets/mise-a-disposition-de-lintegralite-de-la-base-aria-analyse-recherche-et-information-sur-les-accidents-du-barpi).

- Réutilisation non commerciale seulement, avec le BARPI cité.
- Le dépôt ne contient pas les données, seulement le code pour les obtenir et les contrôler.
- Leurs défauts sont mesurés dans le [rapport qualité](docs/05-qualite-donnees.md).

ARIA n'est pas exhaustive : un comptage donne le nombre d'accidents dans la base, jamais le nombre d'accidents réels.

## Documentation

Le [registre](docs/README.md) donne accès au cadrage, aux exigences, à l'architecture, aux décisions et à la matrice de traçabilité.
