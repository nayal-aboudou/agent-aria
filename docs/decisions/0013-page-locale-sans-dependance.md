# ADR-0013 : une page web locale, sans dépendance

État : proposée · 30/12/2026 · Exigences : EF-09, ENF-06, ENF-07

## Contexte

La ligne de commande suffit pour utiliser l'agent, pas pour le montrer. EF-09 demande une page web simple. Trois faits limitent le choix :

- Le projet n'a besoin que de Python, et l'installation a été testée ainsi. [constaté]
- La licence interdit l'usage commercial (DOC-01). Une mise en ligne attendra donc la réponse du BARPI. Elle ouvrirait aussi le quota gratuit du
  modèle à tout le monde.
- Une réponse prend 12 secondes en médiane et 55 au plus, sur les 30 questions de l'examen. [constaté]

## Proposition

Une page servie par Python seul (`http.server`), sur le PC de l'utilisateur. Elle montre la réponse, les fiches citées avec leur lien officiel et
**ce que l'agent a fait**, étape par étape. Ces étapes viennent du journal : l'agent évalué ne change pas.

Le serveur fabrique toute la page. Le script du navigateur ne fait qu'afficher l'attente et envoyer avec Entrée : sans lui, la page marche encore.

## Apparence

Une première version, faite de couleurs douces et de petits textes, ne disait rien du sujet : elle aurait pu servir à n'importe quel formulaire.
Nayal l'a refusée le 30/12/2026, puis a choisi celle-ci parmi deux maquettes. Elle part de deux choses propres aux accidents industriels :

- **La plaque orange** des transports de matières dangereuses donne la forme : la question en haut, une barre noire avec le constat, les preuves
  en bas. La même forme sert pour l'accueil et pour la réponse.
- **L'échelle européenne**, présente sur chaque fiche, devient quatre rangées de six cases. L'accueil montre les accidents survenus à la date du
  jour, choisis par une règle affichée : les sept plus hauts sur cette échelle.

Trois limites des données sont dites sur la page, car elles tromperaient le lecteur :

- L'échelle ne donne jamais un nombre de victimes (R7 de DOC-05).
- Zéro peut vouloir dire « non renseigné » : 28 112 fiches ont zéro partout. [constaté]
- Le 1er du mois compte environ un quart de fiches en plus que les autres jours. [constaté] Une fiche au jour inconnu peut être datée du 1er.

Aucune police n'est téléchargée. La page utilise une police de panneau routier déjà présente sous Windows et macOS, et une police courante
ailleurs. L'affichage a été vérifié avec Arial.

## Règles de sécurité

Une page locale n'est pas à l'abri : un autre site, ouvert dans le même navigateur, peut lui envoyer des demandes et vider le quota.

| Risque | Règle |
|---|---|
| Accès depuis le réseau | le serveur n'écoute que `127.0.0.1`, sans option pour changer |
| Demande envoyée par un autre site | `Origin` et `Host` contrôlés, refus sinon |
| Texte d'une fiche ou d'une réponse qui contient du HTML | tout est échappé, et la page interdit les scripts écrits dans son contenu |
| Lien piégé | seules les adresses `https://` du site ARIA deviennent des liens |
| Quota vidé par des clics répétés | une seule question à la fois, 500 caractères au plus |
| Lecture d'un fichier du PC | trois adresses servies, aucune ne vient de la demande |

## Options écartées

- **Streamlit ou Gradio :** page plus rapide à écrire, mais des dizaines de paquets à installer pour un seul formulaire.
- **FastAPI :** le bon choix pour une API publique. Ici, il ajouterait des dépendances sans rien apporter.
- **Afficher les étapes en direct :** plus vivant, mais il faudrait modifier la boucle de l'agent après l'examen.
- **Un graphique des accidents par année à l'accueil :** il ferait croire à une explosion des accidents dans les années 1990, alors qu'il montre
  surtout le début du recensement.
- **Mettre en ligne maintenant :** voir le contexte.

## Conséquences

- La démonstration se lance avec une commande, après la même installation.
- Pour un recruteur, il faut une vidéo ou une capture : il ne peut pas cliquer sur un lien.
- `http.server` n'est pas fait pour Internet, sa documentation le dit. Une mise en ligne demandera une nouvelle décision.

## À revoir si

Le BARPI donne son accord pour une démonstration en ligne.
