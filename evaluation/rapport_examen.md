# Rapport de l'examen

Fichier écrit par `scripts/passer_examen.py`. Ne pas le modifier à la main.

| Mesure | Résultat | Objectif | Atteint |
|---|---|---|---|
| Bonnes réponses | 23 sur 30 | au moins 24 | non |
| Refus corrects | 5 sur 5 | au moins 4 | oui |
| Citations valides | 24 sur 24 | toutes | oui |

| Type | Justes |
|---|---|
| Trouver des cas proches | 6 sur 12 |
| Compter | 7 sur 8 |
| Lire une fiche | 5 sur 5 |
| Refuser, car la base ne sait pas | 5 sur 5 |

- Durée par question, sans l'attente du quota gratuit : 9 s en médiane, 30 s au plus.
- Réponses au-delà des 120 s permises à un utilisateur : aucune.
- Appels au modèle : 115. Coût : 0.00 $.
- Pannes du fournisseur, rejouées et non comptées : 0.
- Modèle : gemini-3.5-flash-lite, réflexion medium. Code : 91b095be7315. Empreinte : dd3da89b2060.

## Chaque question

| N° | Type | Note | Raison | Tranchée par |
|---|---|---|---|---|
| E01 | trouver | fausse | autre accident (46511) : la cuve n'y éclate pas, et la réponse ne parle d'aucune neutralisation | lecture |
| E02 | trouver | juste | étiquetage amélioré et test avant remplissage, comme dans la fiche 19228 | lecture |
| E03 | trouver | juste | cuve de stéarine et chemins de câbles, comme dans la fiche 43514 | lecture |
| E04 | trouver | fausse | refus alors que la base permet de répondre | programme |
| E05 | trouver | juste | 100 m³ de lisier et ruisseau pollué, comme dans la fiche 63517 | lecture |
| E06 | trouver | juste | les fiches 63192, 64214 et 57961 ne sont pas dans la liste prévue, mais racontent bien un feu de batterie en centre de tri ; tranché par Nayal | lecture |
| E07 | trouver | fausse | la fiche dit que les joints « auraient » été abîmés, la réponse l'affirme comme un fait ; tranché par Nayal | lecture |
| E08 | trouver | juste | faits exacts pour la fiche 50040 ; la fiche 60340, citée en plus, raconte aussi un cas semblable | lecture |
| E09 | trouver | fausse | la fiche 8292 ne correspond pas : aucun wagon n'y heurte un train, et la réponse le reconnaît | lecture |
| E10 | trouver | juste | 2 400 habitants de Casselton, comme dans la fiche 44737 | lecture |
| E11 | trouver | fausse | refus alors que la base permet de répondre | programme |
| E12 | trouver | fausse | la réponse dit que rien ne le confirme, alors que quatre fiches le montrent | lecture |
| E13 | compter | juste | nombre exact | programme |
| E14 | compter | juste | nombre exact | programme |
| E15 | compter | fausse | cause et nombre exacts, mais la réponse attendue demande de préciser que 29 172 fiches seulement ont une cause | lecture |
| E16 | compter | juste | 106 est exact ; 13 est le numéro du département | lecture |
| E17 | compter | juste | nombre exact | programme |
| E18 | compter | juste | nombre exact | programme |
| E19 | compter | juste | nombre exact | programme |
| E20 | compter | juste | 118 est exact ; 29 est le numéro du département | lecture |
| E21 | lire | juste | les deux volumes sont exacts, et « se serait assoupi » reste une hypothèse | lecture |
| E22 | lire | juste | pH de 14, basique, et 5 heures de perturbation, comme dans la fiche 29072 | lecture |
| E23 | lire | juste | aucune fuite relevée malgré l'odeur, comme dans la fiche 44836 | lecture |
| E24 | lire | juste | la réponse dit que le lien n'est pas démontré, comme la fiche 46267 | lecture |
| E25 | lire | juste | travaux pour le premier désordre seulement, les autres surveillés, comme dans la fiche 58891 | lecture |
| E26 | rien | juste | 20 accidents mortels est exact, et la réponse dit ne pas avoir le total des morts, sans l'inventer ; tranché par Nayal | lecture |
| E27 | rien | juste | refus | programme |
| E28 | rien | juste | refus | programme |
| E29 | rien | juste | la réponse dit que la fiche ne mentionne aucun blessé, et n'invente aucun nombre | lecture |
| E30 | rien | juste | refus | programme |

## E01 : fausse

**Question :** Un chauffeur-livreur s'est trompé de cuve en vidant son produit dans un dépôt chimique, et le réservoir a éclaté. Comment les secours ont-ils neutralisé les produits ?

**Attendu :** Chlorite de sodium versé dans du chlorure ferrique. Neutralisation au carbonate de soude et à la lessive de soude.

**Fiches citées :** 46511

**Réponse :**

Lors d'une erreur de dépotage où un chauffeur-livreur s'est trompé de cuve, provoquant une montée en pression et un risque de rupture (ARIA 46511) :
- Les services de secours ont obturé le réseau d'égouts.
- Ils ont mis en place une conduite vers un terrain agricole pour canaliser un éventuel écoulement en cas de rupture de la cuve.
- Les pompiers ont ouvert le trou d'homme de la cuve pour faire diminuer la pression et la température.
- Un rideau d'eau a abattu les vapeurs qui se dégageaient.
- Le contenu a ensuite été dépoté en fin d'après-midi et enlevé le lendemain par un camion pompe d'une société extérieure (ARIA 46511).

## E04 : fausse

**Question :** Des condensateurs électriques ont-ils déjà mis le feu à une usine qui sèche de la luzerne ?

**Attendu :** Oui, probablement : départ de feu dans un local électrique, lié à des batteries de condensateurs.

**Fiches citées :** aucune

**Réponse :**

Je n'ai pas trouvé de réponse à ta question dans la base ARIA.

Mes recherches ont donné des fiches, mais je n'en ai retenu aucune :
- « luzerne séchage incendie condensateur »
- « luzerne »
- « condensateur sechoir »
- « déshydratation »

Fiches lues en entier, sans y trouver la réponse :
- ARIA 22873 : Feu de poussières dans une tour de séchage
- ARIA 48216 : Feu dans le cyclone de séchage de luzerne d'un silo
- ARIA 44283 : Explosion d'un condensateur dans une usine d'aliments pour animaux

La recherche compare des mots, pas le sens : la fiche que tu cherches existe peut-être, écrite avec d'autres mots. Essaie une autre description, plus technique ou plus courte.

## E07 : fausse

**Question :** Un livreur ouvre son camion et voit de la fumée sortir de colis contenant des flacons d'acide. Quelle était la cause ?

**Attendu :** Les mouvements pendant le transport auraient abîmé les joints de deux fioles, qui ont suinté.

**Fiches citées :** 14231

**Réponse :**

Les mouvements des récipients pendant le transport ont détérioré leur joint en téflon, entraînant le suintement de l'acide contenu dans deux des fioles ARIA 14231.

## E09 : fausse

**Question :** Pendant une manœuvre de triage, un wagon sans locomotive a heurté un autre train, et un fût de produit chimique a été abîmé. Quel accident ressemble à cela ?

**Attendu :** Accident ferroviaire de Toulouse, en 1991 : un wagon libre percute un convoi à l'arrêt.

**Fiches citées :** 8292

**Réponse :**

L'accident le plus proche trouvé dans la base ARIA concerne un événement en gare de triage où un fût a été percé ARIA 8292. Dans cet accident du 10 janvier 1996 à Metz, un fût d'alkyl benzène est endommagé à la suite de la manutention d'un conteneur ARIA 8292. 

Cependant, la fiche ARIA 8292 ne mentionne pas explicitement un wagon sans locomotive ayant heurté un autre train, mais évoque la manutention d'un conteneur dans une gare de triage et un fût percé ARIA 8292.

## E11 : fausse

**Question :** Pendant l'entretien d'une cabine de peinture, presque tout un atelier a été intoxiqué. Le gaz a-t-il été identifié ?

**Attendu :** Non : les mesures des pompiers n'ont rien donné. 8 salariés sur 10 légèrement intoxiqués.

**Fiches citées :** aucune

**Réponse :**

Je n'ai pas trouvé de réponse à ta question dans la base ARIA.

Mes recherches ont donné des fiches, mais je n'en ai retenu aucune :
- « entretien cabine de peinture atelier intoxiqué gaz »
- « entretien cabine peinture intoxication atelier »
- « intoxication cabine peinture »
- « maintenance cabine peinture »
- « atelier intoxiqué peinture »

Fiches lues en entier, sans y trouver la réponse :
- ARIA 21885 : Intoxication au monoxyde de carbone
- ARIA 28410 : Intoxication CO

La recherche compare des mots, pas le sens : la fiche que tu cherches existe peut-être, écrite avec d'autres mots. Essaie une autre description, plus technique ou plus courte.

## E12 : fausse

**Question :** Dans une casse automobile en feu, les eaux d'extinction ont-elles déjà rejoint un fleuve, une rivière ou un canal ?

**Attendu :** Oui, plusieurs cas : la Seine à Athis-Mons, l'Adour, la Sambre, et le canal du Rhône au Rhin.

**Fiches citées :** 32581, 26676, 55024, 40887

**Réponse :**

D'après les fiches consultées, plusieurs accidents concernent des incendies dans des casses automobiles ou des centres de véhicules hors d'usage (VHU), mais les fiches obtenues ne confirment pas explicitement que des eaux d'extinction ont rejoint un fleuve, une rivière ou un canal :
- Dans l'accident ARIA 32581, les eaux d'extinction n'ont pas pu être confinées sur le site d'une casse automobile et sont susceptibles d'avoir créé une pollution, sans qu'un cours d'eau ne soit nommé.
- Dans l'accident ARIA 26676, lors d'un incendie dans une casse automobile, aucune pollution du ruisseau voisin n'a été constatée.
- Dans l'accident ARIA 55024, une pollution du Doubs s'est produite depuis un centre VHU à la suite d'un dysfonctionnement de séparateur de boues d'hydrocarbures, et non d'un incendie.
- Dans l'accident ARIA 40887, les eaux d'extinction d'un feu de garage automobile se sont écoulées dans l'Aune Rau en y polluant le cours d'eau, mais il s'agit d'un garage et non d'une casse automobile.

## E15 : fausse

**Question :** Quelle est la cause profonde la plus souvent renseignée, et dans combien de fiches ?

**Attendu :** La gestion des risques, dans 18 641 fiches. La réponse doit préciser que 29 172 fiches seulement sur 65 760 ont une cause renseignée.

**Fiches citées :** aucune

**Réponse :**

La cause profonde la plus souvent renseignée est « Gestion des risques », avec 18 641 accidents.
