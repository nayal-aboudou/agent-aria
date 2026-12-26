# Mesure de la recherche

`DOC-07` · Version 0.2 · État : en rédaction · 26/12/2026

Recherche par mots, sans IA. Pour refaire les mesures : `uv run python scripts/mesurer_recherche.py`.

## 1. Résultat

| Lot | Bonne fiche dans les 10 premiers | Dans les 50 premiers |
|---|---|---|
| 6 questions « trouver » du réglage | 6 sur 6, toujours première | 6 sur 6 |
| 24 descriptions écrites avec d'autres mots | **5 sur 24** | 8 sur 24 |

**Conclusion :** la recherche marche quand l'utilisateur emploie les mots de la fiche, et échoue souvent sinon. Les 6 questions du réglage
étaient trop faciles pour le montrer.

## 2. Pourquoi elle échoue

La recherche compare des lettres, pas des sens. [constaté]

| L'utilisateur écrit | La fiche dit |
|---|---|
| chercheur de fossiles, enterré, éboulement | paléontologue, enseveli, effondrement |
| vitres et miroirs, repas de midi | miroiterie, pause déjeuner |
| bitume, automobile | goudron, voiture |
| mazout, rivière | fioul, « VIENNE » |

**La mesure est sévère :** elle n'accepte qu'une fiche par description. Pour « un tube de chaudière a percé », la fiche visée est 28e, mais la
première parle aussi d'un tube de chaudière percé. Le score sert à comparer des réglages, pas à dire que 19 réponses sur 24 sont inutiles.

## 3. Réglages essayés

| Réglage | Réglage : 10 premiers | Autres mots : 10 premiers | Autres mots : 50 premiers | Décision |
|---|---|---|---|---|
| A. Tous les mots | 6/6 | 5/24 | 8/24 | écarté : jusqu'à 294 ms |
| B. Sans les mots vides (« le », « dans »…) | 6/6 | 5/24 | 8/24 | **gardé** : même score, 2 à 5 fois plus rapide |
| C. B + débuts de mots, pour les pluriels et les conjugaisons | 6/6 | 3/24 | 7/24 | écarté : pas de gain |
| D. B + titre compté 3 fois | 6/6 | 4/24 | 8/24 | écarté : pas de gain |

Entre 3, 4 et 5 sur 24, l'écart est trop petit pour classer B, C et D. On garde le plus simple.

## 4. Vitesse

Objectif ENF-04 : moins de 200 ms. **Tenu : moins de 100 ms sur les 30 descriptions, avec ou sans filtre.**

Trois problèmes trouvés en mesurant :

1. L'extrait était calculé pour toutes les fiches trouvées. Il ne l'est plus que pour les 10 fiches gardées.
2. Avec un filtre de pays, SQLite relançait la recherche pour chaque fiche du pays : plus d'une minute. L'ordre est maintenant imposé.
3. Avec un pays rare ou absent, la recherche montait à 270 ms. Un index sur le pays et l'année a été ajouté à la base.

## 5. Limites

- 24 descriptions, c'est peu. Elles ont été écrites après lecture des fiches, avec des mots volontairement différents, mais avant toute mesure.
- Un vrai utilisateur mélange les deux cas. La vérité est sans doute entre 5 sur 24 et 6 sur 6. [supposé]
- À l'étape 5, le modèle pourra reformuler la demande et chercher plusieurs fois. Cet effet n'est pas mesuré ici.

## 6. Essai d'une recherche par le sens

Un petit modèle de langue compare le sens des textes au lieu des lettres. Critère fixé avant l'essai : au moins 12 sur 24.

| Méthode | Autres mots : 10 premiers |
|---|---|
| Mots seuls | 5/24 |
| Mots et sens fusionnés, dans un cas favorable | 7/24 |

**Non gardée.** Détail, limites et suite dans [ADR-0007](decisions/0007-recherche-par-le-sens.md).

Deux choses apprises :

1. Une fiche entière dilue le sens. Découpée en morceaux courts, la bonne fiche passe de 9 à 12 sur 24 dans un échantillon de 724 fiches.
2. Un petit échantillon flatte le score : les mots seuls font 17 sur 24 parmi 724 fiches, et 5 sur 24 parmi 65 760.
