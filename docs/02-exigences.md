# Exigences

`DOC-02` · Version 1.0 · État : validé · 26/12/2026

Chaque exigence a un identifiant qui ne change jamais. Une exigence abandonnée reste dans le tableau, marquée « retirée ».

## Ce que le système fait

| ID | Exigence | Priorité |
|---|---|---|
| EF-01 | Trouver des accidents proches d'une situation décrite en français | indispensable |
| EF-02 | Lire une fiche complète à partir de son numéro ARIA | indispensable |
| EF-03 | Répondre à une question chiffrée en comptant dans la base | indispensable |
| EF-04 | Citer le numéro ARIA de chaque accident utilisé dans la réponse | indispensable |
| EF-05 | Refuser clairement quand la base ne contient rien de pertinent | indispensable |
| EF-06 | Choisir seul ses outils et leur ordre, selon la question | indispensable |
| EF-07 | Construire la base depuis le fichier officiel par une commande rejouable | indispensable |
| EF-08 | Rejouer un jeu de questions et produire un rapport chiffré | indispensable |
| EF-09 | Poser une question depuis une page web simple | souhaitée |

## Comment il le fait

| ID | Exigence | Cible |
|---|---|---|
| ENF-01 | Fiabilité des citations : le numéro existe et l'agent l'a consulté | 100 %, contrôlé par programme |
| ENF-02 | Traçabilité : chaque réponse est reliée à la version de la base, du code, de la consigne et du modèle | 100 % des réponses |
| ENF-03 | Reproductibilité : une autre personne relance tout avec le README | essai réussi sur un dossier vide |
| ENF-04 | Rapidité de la recherche seule | moins de 200 ms (proposé, à mesurer à l'étape 3) |
| ENF-05 | Coût maîtrisé : plafond par question et plafond total réglables | l'agent s'arrête au plafond |
| ENF-06 | Sécurité : base en lecture seule, aucune clé dans le dépôt, texte des fiches traité comme une donnée | contrôlé par des tests |
| ENF-07 | Licence : usage non commercial, BARPI cité, aucune donnée dans le dépôt | contrôlé avant publication |
| ENF-08 | Modèle remplaçable sans toucher aux outils ni à la recherche | un seul fichier à changer |
