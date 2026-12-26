# ADR-0003 : écrire la boucle de l'agent à la main

État : validée · 26/12/2026 · Exigences : EF-06, ENF-02, ENF-05, ENF-08

## Contexte

L'agent doit appeler le modèle, exécuter l'outil demandé, renvoyer le résultat et recommencer. Des bibliothèques et des services
hébergés le font déjà.

## Décision

Écrire cette boucle nous-mêmes, dans un fichier court.

## Options écartées

| Option | Pour | Contre ici |
|---|---|---|
| LangChain ou LangGraph | connus des recruteurs, beaucoup d'intégrations | cachent la partie à savoir expliquer |
| Boucle fournie par le SDK du modèle | moins de code | lie l'agent à un fournisseur |
| Agent hébergé par le fournisseur | rien à exploiter | moins de contrôle sur le journal et les limites, dépendance forte |

## Conséquences

- Chaque limite (tours, coût, délai) et chaque ligne du journal est à nous, donc à tester.
- Il faut gérer nous-mêmes les erreurs et les nouveaux essais.
- En entretien : « je l'ai écrite, voici pourquoi, et voici quand je prendrais un framework ».

## À revoir si

L'agent a besoin de plusieurs agents, de reprises après arrêt ou d'une validation humaine en cours de route.
